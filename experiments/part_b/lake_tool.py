"""Read the FactoryPulse Delta lake on MinIO with `deltalake` (no Spark).

Two commands, run inside the ida-part-b image on the compose network:

    python lake_tool.py count
        Print "<valid rows> <invalid rows>" of raw_sensor_events and its
        _invalid sibling (0 for a table that does not exist yet).

    python lake_tool.py export --seed S --n N --out DIR
        Copy the raw table to DIR/raw/events-seed-S.parquet, the labels
        sidecar to DIR/labels/labels-seed-S-nN.jsonl, and write
        DIR/runs/lake-seed-S.json with the table version, row counts and the
        checks below. Exit 1 if a check fails.

Checks after export: every event_id is unique; every label's event_id is in
the table; the labelled events are exactly the `critical` events.

MinIO credentials come from the environment (MINIO_ACCESS_KEY,
MINIO_SECRET_KEY), endpoint from MINIO_ENDPOINT, bucket from MINIO_BUCKET.
"""

import argparse
import json
import os
import platform
import sys
from pathlib import Path

import deltalake
import pandas as pd
import pyarrow
import pyarrow.fs as pafs
import pyarrow.parquet as pq
from deltalake import DeltaTable
from deltalake.exceptions import TableNotFoundError

BUCKET = os.environ.get("MINIO_BUCKET", "factorypulse")
ENDPOINT = os.environ.get("MINIO_ENDPOINT", "minio:9000")
RAW = f"s3://{BUCKET}/delta/raw_sensor_events"
INVALID = f"s3://{BUCKET}/delta/raw_sensor_events_invalid"

STORAGE = {
    "AWS_ENDPOINT_URL": f"http://{ENDPOINT}",
    "AWS_ACCESS_KEY_ID": os.environ.get("MINIO_ACCESS_KEY", ""),
    "AWS_SECRET_ACCESS_KEY": os.environ.get("MINIO_SECRET_KEY", ""),
    "AWS_REGION": "us-east-1",
    "AWS_ALLOW_HTTP": "true",
    "AWS_S3_ALLOW_UNSAFE_RENAME": "true",
}


def table_or_none(uri):
    try:
        return DeltaTable(uri, storage_options=STORAGE)
    except TableNotFoundError:
        return None


def row_count(table):
    if table is None:
        return 0
    return table.to_pyarrow_dataset().count_rows()


def count():
    print(row_count(table_or_none(RAW)), row_count(table_or_none(INVALID)))
    return 0


def export(seed, n, out):
    out = Path(out)
    for sub in ("raw", "labels", "runs"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    raw = DeltaTable(RAW, storage_options=STORAGE)
    events = raw.to_pyarrow_table()
    invalid_rows = row_count(table_or_none(INVALID))
    raw_path = out / "raw" / f"events-seed-{seed}.parquet"
    pq.write_table(events, raw_path)

    s3 = pafs.S3FileSystem(
        endpoint_override=ENDPOINT,
        scheme="http",
        access_key=STORAGE["AWS_ACCESS_KEY_ID"],
        secret_key=STORAGE["AWS_SECRET_ACCESS_KEY"],
        region="us-east-1",
    )
    labels_key = f"labels/labels-seed-{seed}-n{n}.jsonl"
    with s3.open_input_stream(f"{BUCKET}/{labels_key}") as stream:
        labels_bytes = stream.read()
    labels_path = out / "labels" / f"labels-seed-{seed}-n{n}.jsonl"
    labels_path.write_bytes(labels_bytes)

    df = events.to_pandas()
    labels = pd.read_json(labels_path, lines=True)
    critical = set(df.loc[df["status"] == "critical", "event_id"])
    labelled = set(labels["event_id"])
    checks = {
        "rows_expected": n,
        "rows_in_table": len(df),
        "rows_invalid_table": invalid_rows,
        "event_ids_unique": bool(df["event_id"].is_unique),
        "labels": len(labels),
        "labels_unique_event_ids": bool(labels["event_id"].is_unique),
        "labels_all_in_table": labelled <= set(df["event_id"]),
        "labels_equal_critical_events": labelled == critical,
        "anomalies_per_kind": labels.groupby("anomaly_kind")["anomaly_id"].nunique().to_dict(),
        "labelled_events_per_kind": labels["anomaly_kind"].value_counts().to_dict(),
    }
    ok = (
        checks["rows_in_table"] == n
        and checks["rows_invalid_table"] == 0
        and checks["event_ids_unique"]
        and checks["labels_unique_event_ids"]
        and checks["labels_all_in_table"]
        and checks["labels_equal_critical_events"]
    )
    meta = {
        "seed": seed,
        "simulator_run_id": sorted(set(labels["run_id"])),
        "delta_table": RAW,
        "delta_version": raw.version(),
        "delta_history": [
            {k: h.get(k) for k in ("version", "timestamp", "operation")}
            for h in raw.history()
        ],
        "files": {"events": raw_path.name, "labels": labels_path.name},
        "checks": checks,
        "checks_passed": ok,
        "environment": {
            "python": platform.python_version(),
            "deltalake": deltalake.__version__,
            "pyarrow": pyarrow.__version__,
            "pandas": pd.__version__,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
    }
    (out / "runs" / f"lake-seed-{seed}.json").write_text(json.dumps(meta, indent=2, default=str))
    print(json.dumps(checks, default=str))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("count")
    ex = sub.add_parser("export")
    ex.add_argument("--seed", type=int, required=True)
    ex.add_argument("--n", type=int, required=True)
    ex.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "count":
        return count()
    return export(args.seed, args.n, args.out)


if __name__ == "__main__":
    sys.exit(main())
