"""SKAB extension, step 2: tuning on the validation files only (entry 17).

Part B's grid and two-step rule (part_b/tune.py), with the SKAB split. Never
reads the test files' windows: prepare(..., "val") returns validation windows.

Usage: python tune_skab.py --windows <dir> --out <results dir>
Outputs: tuning_validation.csv, tuning_steps.md, chosen_settings.json, tuning_meta.json
"""

import argparse
import json
import time
from pathlib import Path

import skab_common
from skab_common import d

skab_common.use_skab_loader()
import tune  # noqa: E402  (Part B's tuning code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    d.setup_torch()
    t0 = time.time()
    g = tune.evaluate_grid(args.windows)
    runtime = round(time.time() - t0, 1)
    g.to_csv(out / "tuning_validation.csv", index=False)
    chosen, step1, best, by_length, step2 = tune.choose(g)
    (out / "chosen_settings.json").write_text(json.dumps(chosen, indent=2))
    md = ["# SKAB: tuning on the validation files", "",
          "Protocol section 9, entries 15 and 17. Validation files only; the test files were not read.", "",
          "## Step 1a: AUC-PR above chance, mean over 3 seeds and 2 sensors", "",
          tune.fmt_table(step1, ["method", "structural", "length", "auc_pr_above_chance"]), "",
          "## Step 1b: best structural setting per method and length", "",
          tune.fmt_table(best, ["method", "length", "structural", "auc_pr_above_chance"]), "",
          "Mean over the three methods, per length:", "",
          tune.fmt_table(by_length.reset_index(), ["length", "auc_pr_above_chance"]), "",
          f"Chosen window length: **{chosen['length']}**.", "",
          "## Step 2: F1 (both sensors pooled), mean over 3 seeds, at the chosen length", "",
          tune.fmt_table(step2[step2.length == chosen["length"]],
                         ["method", "structural", "cutoff", "f1"]), "",
          "## Chosen settings", ""]
    for m, s in chosen["methods"].items():
        md.append(f"- {m}: structural `{s['structural']}`, cut-off `{s['cutoff']}`")
    (out / "tuning_steps.md").write_text("\n".join(md) + "\n")
    meta = {"environment": d.environment(), "seeds": d.SEEDS, "runtime_seconds": runtime,
            "split": "entry 17: first 400 rows and normal-only file train; files halved per folder",
            "n_rows": len(g)}
    (out / "tuning_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"chosen": chosen, "runtime_seconds": runtime}, indent=2))


if __name__ == "__main__":
    main()
