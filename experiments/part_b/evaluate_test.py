"""Part B, step 3b: one final test run per seed (protocol 4.3, entry 15).

Reads chosen_settings.json written by tune.py and never changes it. For each
seed, trains each method on the training part (same seeds as in tuning, so the
same models) and scores the test part, at the chosen settings and at Article 1's
default settings, both at the chosen window length.

Usage: python evaluate_test.py --windows <dir> --results <results dir>
Outputs: test_runs.csv, test_ranking_per_sensor.csv, quality_table.md, test_meta.json
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

import detectors as d


def settings(chosen):
    out = {}
    for m in d.METHODS:
        out[(m, "chosen")] = chosen["methods"][m]
        out[(m, "default")] = d.DEFAULTS[m]
    return out


def boundary_anomalies(w):
    """Injected anomalies with windows in both the validation and test parts."""
    ids = {}
    for part in ("val", "test"):
        s = w[(w["part"] == part) & (w["anomaly_ids"] != "")]["anomaly_ids"]
        ids[part] = {a for v in s for a in v.split(",")}
    return len(ids["val"] & ids["test"])


def run(windows_dir, chosen):
    length = chosen["length"]
    conf = settings(chosen)
    seed_rows, sensor_rows, notes = [], [], {}
    for seed in d.SEEDS:
        w = d.load_windows(windows_dir, seed, length)
        test = w[w["part"] == "test"]
        notes[seed] = {"test_windows": len(test),
                       "test_per_kind": test["kind"].value_counts().to_dict(),
                       "anomalies_crossing_val_test": boundary_anomalies(w)}
        per = {k: [] for k in conf}
        for sensor in d.SENSORS:
            Xtr, Xte, ev = d.prepare(w, sensor, "test")
            y = ev["is_anomalous"].to_numpy(bool)
            for (method, setting), s in conf.items():
                score, flags = d.run_method(method, s["structural"], [s["cutoff"]], Xtr, Xte, seed)
                (flag,) = flags.values()  # one cut-off was passed
                sensor_rows.append({"seed": seed, "sensor": sensor, "method": method,
                                    "setting": setting, **d.ranking_metrics(y, score),
                                    **d.flag_metrics(y, flag)})
                per[(method, setting)].append(pd.DataFrame(
                    {"kind": ev["kind"], "y": y, "flag": flag}))
        for (method, setting), parts in per.items():
            p = pd.concat(parts, ignore_index=True)
            ranks = [r for r in sensor_rows if r["seed"] == seed and r["method"] == method
                     and r["setting"] == setting]
            row = {"seed": seed, "method": method, "setting": setting, "length": length,
                   "structural": conf[(method, setting)]["structural"],
                   "cutoff": conf[(method, setting)]["cutoff"],
                   "roc_auc": np.mean([r["roc_auc"] for r in ranks]),
                   "auc_pr": np.mean([r["auc_pr"] for r in ranks]),
                   **d.flag_metrics(p["y"].to_numpy(bool), p["flag"].to_numpy(bool)),
                   "false_alarm_rate": float(p.loc[~p["y"], "flag"].mean())}
            for k in d.KINDS:  # mixed windows left out (entry 13)
                sel = p[p["kind"] == k]
                row[f"n_{k}"] = len(sel)
                row[f"recall_{k}"] = float(sel["flag"].mean()) if len(sel) else np.nan
            row["n_mixed"] = int((p["kind"] == "mixed").sum())
            seed_rows.append(row)
    return pd.DataFrame(seed_rows), pd.DataFrame(sensor_rows), notes


def ms(series):
    return f"{series.mean():.3f} ± {series.std(ddof=1):.3f}"


def quality_md(runs, chosen, notes):
    length = chosen["length"]
    lines = ["# Detection quality on the test part (RQ1)", "",
             f"Window length {length} (chosen on validation). Mean ± standard deviation (n − 1) "
             "over 3 seeds. ROC-AUC and AUC-PR: per sensor, then averaged over the two sensors. "
             "Precision, recall, F1, false-alarm rate and recall per kind: both sensors pooled. "
             "Protocol section 4.3 and section 9, entries 13 and 15.", "",
             "## Overall", "",
             "| Method | Settings | Structural | Cut-off | ROC-AUC | AUC-PR | Precision | Recall | F1 | False-alarm rate |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for m in d.METHODS:
        for s in ("default", "chosen"):
            g = runs[(runs.method == m) & (runs.setting == s)]
            r0 = g.iloc[0]
            lines.append(f"| {m} | {s} | {r0.structural} | {r0.cutoff} | {ms(g.roc_auc)} | "
                         f"{ms(g.auc_pr)} | {ms(g.precision)} | {ms(g.recall)} | {ms(g.f1)} | "
                         f"{ms(g.false_alarm_rate)} |")
    lines += ["", "## Recall per anomaly kind", "",
              "| Method | Settings | Spike (global) | Strong drift (global) | Subtle drift (subtle) |",
              "|---|---|---|---|---|"]
    for m in d.METHODS:
        for s in ("default", "chosen"):
            g = runs[(runs.method == m) & (runs.setting == s)]
            lines.append(f"| {m} | {s} | " + " | ".join(ms(g[f"recall_{k}"]) for k in d.KINDS) + " |")
    g = runs[(runs.method == d.METHODS[0]) & (runs.setting == "chosen")]
    counts = "; ".join(f"seed {r.seed}: spike {r.n_spike}, strong drift {r.n_strong_drift}, "
                       f"subtle drift {r.n_subtle_drift}, mixed {r.n_mixed}"
                       for r in g.itertuples())
    cross = ", ".join(f"seed {s}: {n['anomalies_crossing_val_test']}" for s, n in notes.items())
    lines += ["", f"Anomalous test windows per kind (both sensors): {counts}. "
              "Mixed windows count as anomalous in the overall table and are left out of "
              "recall per kind (entry 13).", "",
              f"Injected anomalies with windows in both the validation and the test part: {cross}.",
              ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", required=True)
    ap.add_argument("--results", required=True)
    args = ap.parse_args()
    res = Path(args.results)
    chosen = json.loads((res / "chosen_settings.json").read_text())
    d.setup_torch()
    t0 = time.time()
    runs, sensors, notes = run(args.windows, chosen)
    runtime = round(time.time() - t0, 1)
    runs.to_csv(res / "test_runs.csv", index=False)
    sensors.to_csv(res / "test_ranking_per_sensor.csv", index=False)
    (res / "quality_table.md").write_text(quality_md(runs, chosen, notes))
    meta = {"environment": d.environment(), "chosen": chosen, "seeds": d.SEEDS,
            "runtime_seconds": runtime, "notes": {str(k): v for k, v in notes.items()}}
    (res / "test_meta.json").write_text(json.dumps(meta, indent=2, default=int))
    print((res / "quality_table.md").read_text())


if __name__ == "__main__":
    main()
