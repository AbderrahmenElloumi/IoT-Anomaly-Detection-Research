"""Part B, step 3a: tuning on the validation part only (protocol 4.3, entry 15).

Never reads the test part's labels or scores: prepare(..., "val") returns
validation windows only.

Step 1: window length (one for all methods) and structural setting, by AUC-PR
        above chance, mean over seeds and sensors.
Step 2: cut-off, by F1 on both sensors pooled, mean over seeds.

Usage: python tune.py --windows <dir> --out <results dir>
Outputs: tuning_validation.csv, tuning_steps.md, chosen_settings.json, tuning_meta.json
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

import detectors as d


def evaluate_grid(windows_dir):
    rows = []
    for seed in d.SEEDS:
        for length in d.LENGTHS:
            w = d.load_windows(windows_dir, seed, length)
            for sensor in d.SENSORS:
                Xtr, Xval, ev = d.prepare(w, sensor, "val")
                y = ev["is_anomalous"].to_numpy(bool)
                for method in d.METHODS:
                    for structural, cutoffs in d.grid(method):
                        score, flags = d.run_method(method, structural, cutoffs, Xtr, Xval, seed)
                        rank = d.ranking_metrics(y, score)
                        for cutoff, flag in flags.items():
                            rows.append({"seed": seed, "length": length, "sensor": sensor,
                                         "method": method, "structural": str(structural),
                                         "cutoff": cutoff, "n_train": len(Xtr),
                                         "n_val": len(y), **rank, **d.flag_metrics(y, flag)})
                print(f"seed {seed} length {length} {sensor} done", flush=True)
    return pd.DataFrame(rows)


def choose(g):
    # Step 1: one value per (method, structural, length, seed, sensor); the
    # cut-off does not change the ranking metrics.
    rank = g.drop_duplicates(["method", "structural", "length", "seed", "sensor"])
    step1 = (rank.groupby(["method", "structural", "length"])["auc_pr_above_chance"]
             .mean().reset_index())
    best = step1.loc[step1.groupby(["method", "length"])["auc_pr_above_chance"].idxmax()]
    by_length = best.groupby("length")["auc_pr_above_chance"].mean()
    length = int(by_length.idxmax())
    chosen = {"length": length, "methods": {}}
    # Step 2: F1 on both sensors pooled, per seed, then mean over seeds.
    pooled = (g.groupby(["method", "structural", "length", "cutoff", "seed"])[["TP", "FP", "FN"]]
              .sum().reset_index())
    pooled["f1"] = 2 * pooled.TP / (2 * pooled.TP + pooled.FP + pooled.FN).replace(0, np.nan)
    pooled["f1"] = pooled["f1"].fillna(0.0)
    step2 = pooled.groupby(["method", "structural", "length", "cutoff"])["f1"].mean().reset_index()
    for method in d.METHODS:
        structural = best[(best.method == method) & (best.length == length)]["structural"].iloc[0]
        cands = step2[(step2.method == method) & (step2.structural == structural)
                      & (step2.length == length)]
        cutoff = float(cands.loc[cands["f1"].idxmax(), "cutoff"])  # ties: first in grid order
        chosen["methods"][method] = {"structural": structural, "cutoff": cutoff}
    return chosen, step1, best, by_length, step2


def fmt_table(df, cols):
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c])
                                       for c in cols) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    d.setup_torch()

    t0 = time.time()
    g = evaluate_grid(args.windows)
    runtime = round(time.time() - t0, 1)
    g.to_csv(out / "tuning_validation.csv", index=False)

    chosen, step1, best, by_length, step2 = choose(g)
    (out / "chosen_settings.json").write_text(json.dumps(chosen, indent=2))
    md = ["# Tuning on the validation part",
          "",
          "Protocol section 4.3 and section 9, entry 15. Validation part only; the test part was not read.",
          "",
          "## Step 1a: AUC-PR above chance, mean over 3 seeds and 2 sensors",
          "",
          fmt_table(step1, ["method", "structural", "length", "auc_pr_above_chance"]),
          "",
          "## Step 1b: best structural setting per method and length",
          "",
          fmt_table(best, ["method", "length", "structural", "auc_pr_above_chance"]),
          "",
          "Mean over the three methods, per length:",
          "",
          fmt_table(by_length.reset_index(), ["length", "auc_pr_above_chance"]),
          "",
          f"Chosen window length: **{chosen['length']}**.",
          "",
          "## Step 2: F1 (both sensors pooled), mean over 3 seeds, at the chosen length",
          "",
          fmt_table(step2[step2.length == chosen["length"]],
                    ["method", "structural", "cutoff", "f1"]),
          "",
          "## Chosen settings",
          ""]
    for m, s in chosen["methods"].items():
        md.append(f"- {m}: structural `{s['structural']}`, cut-off `{s['cutoff']}`")
    (out / "tuning_steps.md").write_text("\n".join(md) + "\n")
    meta = {"environment": d.environment(), "seeds": d.SEEDS, "runtime_seconds": runtime,
            "split": {"train_end": d.TRAIN_END, "val_end": d.VAL_END},
            "n_rows": len(g)}
    (out / "tuning_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"chosen": chosen, "runtime_seconds": runtime}, indent=2))


if __name__ == "__main__":
    main()
