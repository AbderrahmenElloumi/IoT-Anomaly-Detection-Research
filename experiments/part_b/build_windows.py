"""Part B, step 2: cut the exported lake into windows with nine statistics and labels.

    python build_windows.py --data data --seeds 0 1 2 --lengths 10 20 40

Input per seed (written by lake_tool.py export):
    data/raw/events-seed-S.parquet          the Delta table, as read by deltalake
    data/labels/labels-seed-S-n*.jsonl      the simulator's labels sidecar

Output:
    data/windows/windows-seed-S-L{L}.parquet  one row per window
    results/window_shares.csv and .md         share of anomalous windows per kind
    data/runs/windows-meta.json               ordering ties, NaN checks, versions

Protocol section 4.2:
- Readings of one machine and one sensor (temperature or vibration), in time
  order, are cut into consecutive non-overlapping windows of L readings. The
  last incomplete window of each stream is dropped.
- Nine statistics per window (Article 1): mean, sd, rms, skewness, kurtosis,
  crest, form, max, min.
- A window is anomalous if it contains at least one labelled (injected)
  event. Its kind is the kind of that event; a window holding events of two
  kinds is marked "mixed" here and counted separately (per-kind flags kept).

Time order: `ts` has one-second resolution and several events share a second.
Ties inside one stream are broken by the event's position inside its anomaly
(keeps drift order), then by event_id. The nine statistics do not depend on
the order inside a window; only which window a tied event falls in can change.
"""

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats

SENSORS = ("temperature", "vibration")
KINDS = ("spike", "strong_drift", "subtle_drift")
FEATURES = ("mean", "sd", "rms", "skewness", "kurtosis", "crest", "form", "max", "min")


def load_seed(data, seed):
    events = pd.read_parquet(data / "raw" / f"events-seed-{seed}.parquet")
    (labels_path,) = sorted((data / "labels").glob(f"labels-seed-{seed}-n*.jsonl"))
    labels = pd.read_json(labels_path, lines=True)
    df = events[events["sensor_type"].isin(SENSORS)].merge(
        labels[["event_id", "anomaly_kind", "anomaly_id", "position"]], on="event_id", how="left"
    )
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df["position_key"] = df["position"].fillna(-1)
    df = df.sort_values(["machine_id", "sensor_type", "ts", "position_key", "event_id"], kind="mergesort")
    ties = int(df.duplicated(["machine_id", "sensor_type", "ts"], keep=False).sum())
    return df.reset_index(drop=True), ties, labels_path.name


def nine_statistics(x):
    """x: array of shape (windows, L). Population (biased) moments.

    After the StandardScaler of section 4.3, the choice of ddof, of biased or
    unbiased skewness/kurtosis and of excess or plain kurtosis does not change
    any result: for a fixed L each is an affine map of the other.
    """
    rms = np.sqrt(np.mean(x**2, axis=1))
    abs_x = np.abs(x)
    return {
        "mean": x.mean(axis=1),
        "sd": x.std(axis=1, ddof=0),
        "rms": rms,
        "skewness": stats.skew(x, axis=1, bias=True),
        "kurtosis": stats.kurtosis(x, axis=1, fisher=True, bias=True),
        "crest": abs_x.max(axis=1) / rms,
        "form": rms / abs_x.mean(axis=1),
        "max": x.max(axis=1),
        "min": x.min(axis=1),
    }


def windows_for(df, seed, length):
    rows = []
    for (machine, sensor), g in df.groupby(["machine_id", "sensor_type"], sort=True):
        n_win = len(g) // length
        if n_win == 0:
            continue
        g = g.iloc[: n_win * length]
        x = g["value"].to_numpy(dtype=float).reshape(n_win, length)
        kind = g["anomaly_kind"].to_numpy(dtype=object).reshape(n_win, length)
        aid = g["anomaly_id"].to_numpy(dtype=float).reshape(n_win, length)
        ts = g["ts"].to_numpy().reshape(n_win, length)
        out = pd.DataFrame(nine_statistics(x))
        out.insert(0, "seed", seed)
        out.insert(1, "machine_id", machine)
        out.insert(2, "sensor_type", sensor)
        out.insert(3, "window_index", np.arange(n_win))
        out["start_ts"] = ts[:, 0]
        out["end_ts"] = ts[:, -1]
        labelled = pd.notna(kind)
        out["n_anomalous_events"] = labelled.sum(axis=1)
        for k in KINDS:
            out[f"has_{k}"] = (kind == k).any(axis=1)
        out["anomaly_ids"] = [
            ",".join(str(int(a)) for a in sorted(set(r[~np.isnan(r)]))) for r in aid
        ]
        rows.append(out)
    w = pd.concat(rows, ignore_index=True)
    w["is_anomalous"] = w["n_anomalous_events"] > 0
    n_kinds = w[[f"has_{k}" for k in KINDS]].sum(axis=1)
    w["kind"] = "normal"
    for k in KINDS:
        w.loc[w[f"has_{k}"] & (n_kinds == 1), "kind"] = k
    w.loc[n_kinds > 1, "kind"] = "mixed"
    return w


def share_rows(w, seed, length):
    groups = [("both", w)] + [(s, w[w["sensor_type"] == s]) for s in SENSORS]
    rows = []
    for sensor, g in groups:
        n = len(g)
        row = {
            "seed": seed,
            "length": length,
            "sensor": sensor,
            "windows": n,
            "anomalous": int(g["is_anomalous"].sum()),
            "share_anomalous": g["is_anomalous"].mean(),
        }
        for k in (*KINDS, "mixed"):
            row[f"windows_{k}"] = int((g["kind"] == k).sum())
            row[f"share_{k}"] = (g["kind"] == k).mean()
        rows.append(row)
    return rows


def markdown(shares):
    both = shares[shares["sensor"] == "both"]
    lines = [
        "# Share of anomalous windows per kind",
        "",
        "Temperature and vibration windows together, non-overlapping, read from the Delta table of each pipeline run.",
        "Shares are of all windows. A window's kind is the kind of its injected events; \"mixed\" holds events of two kinds.",
        "",
        "| Seed | Length | Windows | Anomalous | Spike | Strong drift | Subtle drift | Mixed |",
        "|---|---|---|---|---|---|---|---|",
    ]
    pct = lambda v: f"{100 * v:.1f}%"
    for _, r in both.iterrows():
        lines.append(
            f"| {r.seed} | {r.length} | {r.windows:,} | {pct(r.share_anomalous)} ({r.anomalous}) | "
            f"{pct(r.share_spike)} ({r.windows_spike}) | {pct(r.share_strong_drift)} ({r.windows_strong_drift}) | "
            f"{pct(r.share_subtle_drift)} ({r.windows_subtle_drift}) | {r.windows_mixed} |"
        )
    lines += ["", "Per sensor: `window_shares.csv`.", ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--results", default="results")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--lengths", type=int, nargs="+", default=[10, 20, 40])
    args = p.parse_args(argv)
    data, results = Path(args.data), Path(args.results)
    (data / "windows").mkdir(parents=True, exist_ok=True)
    (data / "runs").mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)

    shares, meta = [], {"seeds": {}, "features": FEATURES, "sensors": SENSORS}
    for seed in args.seeds:
        df, ties, labels_file = load_seed(data, seed)
        seed_meta = {
            "labels_file": labels_file,
            "readings_temperature_vibration": len(df),
            "readings_in_ts_ties_within_stream": ties,
            "labelled_readings": int(df["anomaly_kind"].notna().sum()),
            "windows": {},
        }
        for length in args.lengths:
            w = windows_for(df, seed, length)
            nan_rows = int(w[list(FEATURES)].isna().any(axis=1).sum())
            w.to_parquet(data / "windows" / f"windows-seed-{seed}-L{length}.parquet", index=False)
            seed_meta["windows"][length] = {"windows": len(w), "rows_with_nan_feature": nan_rows}
            shares += share_rows(w, seed, length)
        meta["seeds"][seed] = seed_meta

    shares = pd.DataFrame(shares)
    shares.to_csv(results / "window_shares.csv", index=False, float_format="%.5f")
    (results / "window_shares.md").write_text(markdown(shares))
    meta["environment"] = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "container_limits": "2 CPUs, 2 GB RAM (docker run --cpus=2 --memory=2g)",
    }
    (data / "runs" / "windows-meta.json").write_text(json.dumps(meta, indent=2))
    print(markdown(shares))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
