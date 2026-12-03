"""SKAB extension, step 3: one test run per seed (entry 17).

Reads chosen_settings.json written by tune_skab.py and never changes it. Same
models as in tuning (same training windows and seeds), scored on the test files,
at the chosen and at Article 1's default settings. Overall metrics as in Part B;
recall per folder as description only (SKAB has no global or subtle labels).

Usage: python evaluate_test_skab.py --windows <dir> --results <results dir>
Outputs: test_runs.csv, test_ranking_per_sensor.csv, quality_table.md, test_meta.json
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

import skab_common
from skab_common import FOLDERS, d

skab_common.use_skab_loader()
from evaluate_test import ms, settings  # noqa: E402  (Part B's helpers)


def run(windows_dir, chosen):
    length = chosen["length"]
    conf = settings(chosen)
    seed_rows, sensor_rows, notes = [], [], {}
    for seed in d.SEEDS:
        w = d.load_windows(windows_dir, seed, length)
        test = w[w["part"] == "test"]
        notes[seed] = {"test_files": sorted(set(test["file"])), "test_windows": len(test),
                       "test_per_kind": test["kind"].value_counts().to_dict()}
        per = {k: [] for k in conf}
        for sensor in d.SENSORS:
            Xtr, Xte, ev = d.prepare(w, sensor, "test")
            y = ev["is_anomalous"].to_numpy(bool)
            for (method, setting), s in conf.items():
                score, flags = d.run_method(method, s["structural"], [s["cutoff"]], Xtr, Xte, seed)
                (flag,) = flags.values()
                sensor_rows.append({"seed": seed, "sensor": sensor, "method": method,
                                    "setting": setting, **d.ranking_metrics(y, score),
                                    **d.flag_metrics(y, flag)})
                per[(method, setting)].append(pd.DataFrame({"kind": ev["kind"], "y": y, "flag": flag}))
        for (method, setting), parts in per.items():
            p = pd.concat(parts, ignore_index=True)
            ranks = [r for r in sensor_rows if r["seed"] == seed and r["method"] == method
                     and r["setting"] == setting]
            row = {"seed": seed, "method": method, "setting": setting, "length": length,
                   "structural": conf[(method, setting)]["structural"],
                   "cutoff": conf[(method, setting)]["cutoff"],
                   "roc_auc": np.mean([r["roc_auc"] for r in ranks]),
                   "auc_pr": np.mean([r["auc_pr"] for r in ranks]),
                   "share": np.mean([r["share"] for r in ranks]),
                   **d.flag_metrics(p["y"].to_numpy(bool), p["flag"].to_numpy(bool)),
                   "false_alarm_rate": float(p.loc[~p["y"], "flag"].mean())}
            for k in FOLDERS:
                sel = p[p["kind"] == k]
                row[f"n_{k}"] = len(sel)
                row[f"recall_{k}"] = float(sel["flag"].mean()) if len(sel) else np.nan
            seed_rows.append(row)
    return pd.DataFrame(seed_rows), pd.DataFrame(sensor_rows), notes


def quality_md(runs, chosen):
    lines = ["# SKAB: detection quality on the test files", "",
             f"Window length {chosen['length']} (chosen on the validation files). Mean ± standard "
             "deviation (n − 1) over 3 seeds; each seed has its own split of the files. ROC-AUC and "
             "AUC-PR: per sensor, then averaged over the two sensors. Precision, recall, F1, "
             "false-alarm rate and recall per folder: both sensors pooled. Protocol section 9, "
             "entry 17. Not comparable with Part B's AUC-PR: the share of anomalous windows differs.", "",
             "## Overall", "",
             "| Method | Settings | Structural | Cut-off | ROC-AUC | AUC-PR | Share anomalous (AUC-PR chance) | Precision | Recall | F1 | False-alarm rate |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in d.METHODS:
        for s in ("default", "chosen"):
            g = runs[(runs.method == m) & (runs.setting == s)]
            r0 = g.iloc[0]
            lines.append(f"| {m} | {s} | {r0.structural} | {r0.cutoff} | {ms(g.roc_auc)} | "
                         f"{ms(g.auc_pr)} | {ms(g.share)} | {ms(g.precision)} | {ms(g.recall)} | "
                         f"{ms(g.f1)} | {ms(g.false_alarm_rate)} |")
    lines += ["", "## Recall per folder (description only)", "",
              "| Method | Settings | valve1 | valve2 | other |", "|---|---|---|---|---|"]
    for m in d.METHODS:
        for s in ("default", "chosen"):
            g = runs[(runs.method == m) & (runs.setting == s)]
            lines.append(f"| {m} | {s} | " + " | ".join(ms(g[f"recall_{k}"]) for k in FOLDERS) + " |")
    g = runs[(runs.method == d.METHODS[0]) & (runs.setting == "chosen")]
    counts = "; ".join(f"seed {r.seed}: valve1 {r.n_valve1}, valve2 {r.n_valve2}, other {r.n_other}"
                       for r in g.itertuples())
    lines += ["", f"Anomalous test windows per folder (both sensors): {counts}.", ""]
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
    runs.to_csv(res / "test_runs.csv", index=False)
    sensors.to_csv(res / "test_ranking_per_sensor.csv", index=False)
    (res / "quality_table.md").write_text(quality_md(runs, chosen))
    meta = {"environment": d.environment(), "chosen": chosen, "seeds": d.SEEDS,
            "runtime_seconds": round(time.time() - t0, 1),
            "notes": {str(k): v for k, v in notes.items()}}
    (res / "test_meta.json").write_text(json.dumps(meta, indent=2, default=int))
    print((res / "quality_table.md").read_text())


if __name__ == "__main__":
    main()
