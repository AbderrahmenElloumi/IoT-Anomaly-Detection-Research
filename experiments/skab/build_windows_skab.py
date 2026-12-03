"""SKAB extension, step 1: windows and nine statistics (protocol section 9, entry 17).

Reads the 35 SKAB v0.9 files directly (not through the pipeline). Two sensors:
Temperature (as temperature) and Accelerometer1RMS (as vibration). Non-overlapping
windows of consecutive rows inside each file, from row 0; the last incomplete
window is dropped. Same nine statistics as Part B (part_b/build_windows.py).
A window is anomalous if it holds at least one row with anomaly = 1.

The split into training, validation and test depends on the seed and is made
when the windows are loaded (skab_common.py), not here.

Usage: python build_windows_skab.py --data <SKAB repo>/data --out <windows dir> --results <dir>
Outputs: windows-L{10,20,40}.parquet, window_shares.md, windows_meta.json
"""

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "part_b"))
from build_windows import nine_statistics  # noqa: E402  (same formulas as Part B)

SENSOR_COLUMNS = {"temperature": "Temperature", "vibration": "Accelerometer1RMS"}
LENGTHS = [10, 20, 40]
TRAIN_ROWS = 400  # SKAB authors' train_size (core/utils.py)


def read_files(data_dir):
    files = sorted(Path(data_dir).glob("*/*.csv"))
    out = []
    for f in files:
        df = pd.read_csv(f, sep=";")
        folder = f.parent.name
        if folder == "anomaly-free":
            df["anomaly"] = 0
        out.append((f"{folder}/{f.name}", folder, df,
                    hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def windows(files, length):
    rows = []
    for name, folder, df, _ in files:
        n_win = len(df) // length
        lab = df["anomaly"].to_numpy(int)[: n_win * length].reshape(n_win, length)
        for sensor, col in SENSOR_COLUMNS.items():
            x = df[col].to_numpy(float)[: n_win * length].reshape(n_win, length)
            out = pd.DataFrame(nine_statistics(x))
            out.insert(0, "file", name)
            out.insert(1, "folder", folder)
            out.insert(2, "sensor_type", sensor)
            out.insert(3, "window_index", np.arange(n_win))
            out["row_start"] = np.arange(n_win) * length
            out["n_anomalous_rows"] = lab.sum(axis=1)
            rows.append(out)
    w = pd.concat(rows, ignore_index=True)
    w["is_anomalous"] = w["n_anomalous_rows"] > 0
    w["kind"] = np.where(w["is_anomalous"], w["folder"], "normal")
    w["in_first_rows"] = (w["folder"] == "anomaly-free") | (w["row_start"] + length <= TRAIN_ROWS)
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--results", required=True)
    args = ap.parse_args()
    out, res = Path(args.out), Path(args.results)
    files = read_files(args.data)
    feats = list(nine_statistics(np.zeros((1, 2))).keys())
    meta = {"files": {n: {"rows": len(df), "sha256": h} for n, _, df, h in files},
            "n_files": len(files), "lengths": {}}
    lines = ["# SKAB windows", "", "Protocol section 9, entry 17. Both sensors counted.", "",
             "| Length | Windows | Anomalous | Share | Training windows (normal, before row 400 or normal-only file) | Missing values |",
             "|---|---|---|---|---|---|"]
    for length in LENGTHS:
        w = windows(files, length)
        w.to_parquet(out / f"windows-L{length}.parquet", index=False)
        n_missing = int(w[feats].isna().sum().sum())
        n_train = int((w["in_first_rows"] & ~w["is_anomalous"]).sum())
        meta["lengths"][length] = {"windows": len(w), "anomalous": int(w.is_anomalous.sum()),
                                   "missing_values": n_missing,
                                   "missing_by_feature": w[feats].isna().sum().to_dict()}
        lines.append(f"| {length} | {len(w)} | {int(w.is_anomalous.sum())} | "
                     f"{w.is_anomalous.mean():.3f} | {n_train} | {n_missing} |")
    meta["environment"] = {"python": platform.python_version(), "numpy": np.__version__,
                           "pandas": pd.__version__, "platform": platform.platform()}
    (res / "window_shares.md").write_text("\n".join(lines) + "\n")
    (res / "windows_meta.json").write_text(json.dumps(meta, indent=2, default=int))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
