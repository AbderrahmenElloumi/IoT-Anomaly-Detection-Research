"""Collects the final tables and draws the figures for the report (protocol 7, section 9 entry 16).

Everything in experiments/results/ is written by this script from the part
folders; nothing there is edited by hand. Re-run after any change in a part's
results.

Usage (from experiments/): python make_report_assets.py --root . --out results
Image: ida-report:1 (report.Dockerfile, requirements-report.txt)
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

METHODS = ["Z-score", "Isolation Forest", "Autoencoder"]
KINDS = [("spike", "Spike\n(global)"), ("strong_drift", "Strong\ndrift\n(global)"),
         ("subtle_drift", "Subtle\ndrift\n(subtle)")]
# Reference categorical palette, first three slots (validated all-pairs, light).
COLORS = {"Z-score": "#2a78d6", "Isolation Forest": "#eb6834", "Autoencoder": "#1baf7a"}
LABEL_SIDE = {"Z-score": (-10, 0, "right", "center"),
              "Isolation Forest": (10, 12, "right", "bottom"),
              "Autoencoder": (10, 0, "left", "center")}  # label offsets that avoid overlap in the quality-against-cost figure
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
# Figure text per language; "fr" figures are copies for the French report (protocol section 9, entry 21).
TEXT = {
    "en": {"suffix": "", "kinds": dict(KINDS), "methods": {m: m for m in METHODS},
           "pipe_bands": ["FactoryPulse prototype: streaming pipeline",
                          "This study: batch jobs on the stored table"],
           "pipe_top": [("Simulator", "8 machines, 2 sites,\n16 sensor streams used"),
                        ("Apache Kafka", "sensor events"),
                        ("Spark Structured\nStreaming", ""),
                        ("Delta table", "after the prototype's\nbatch merge")],
           "pipe_bottom": [("Read the table", "deltalake library,\nwithout Spark"),
                           ("Windows and\nfeatures", ""),
                           ("Detectors", "Z-score,\nIsolation Forest,\nAutoencoder"),
                           ("Evaluation", "detection quality\nand cost")],
           "pipe_labels": "Labels file: never enters the pipeline, used only to evaluate",
           "recall_titles": ["Article 1 default settings", "Chosen settings (tuned on validation)"],
           "recall_ylabel": "Recall on the test part",
           "cost_xlabel": "Inference time, ms per 1,000 windows (log scale)",
           "cost_ylabel": "AUC-PR on the test part"},
    "fr": {"suffix": "_fr",
           "pipe_bands": ["Prototype FactoryPulse : pipeline de streaming",
                          "Cette étude : traitements par lots sur la table stockée"],
           "pipe_top": [("Simulateur", "8 machines, 2 sites,\n16 flux de capteurs\nutilisés"),
                        ("Apache Kafka", "événements\ndes capteurs"),
                        ("Spark Structured\nStreaming", ""),
                        ("Table Delta", "après la fusion par lots\ndu prototype")],
           "pipe_bottom": [("Lecture de\nla table", "bibliothèque deltalake,\nsans Spark"),
                           ("Fenêtres et\ncaractéristiques", ""),
                           ("Détecteurs", "Z-score,\nIsolation Forest,\nAutoencodeur"),
                           ("Évaluation", "qualité de détection\net coût")],
           "pipe_labels": ("Fichier d'étiquettes : n'entre jamais dans le pipeline, "
                           "sert uniquement à évaluer"),
           "kinds": {"spike": "Pic\n(globale)", "strong_drift": "Dérive\nforte\n(globale)",
                     "subtle_drift": "Dérive\nsubtile\n(subtile)"},  # 3 lines: longer French labels
           "methods": {"Z-score": "Z-score", "Isolation Forest": "Isolation Forest",
                       "Autoencoder": "Autoencodeur"},
           "recall_titles": ["Réglages par défaut de l'Article 1",
                           "Réglages choisis (ajustés sur la validation)"],
           "recall_ylabel": "Rappel sur la partie de test",
           "cost_xlabel": "Temps d'inférence, ms pour 1 000 fenêtres\n(échelle log)",
           "cost_ylabel": "AUC-PR sur la partie de test"},
}


def num(text, lang):
    """French figures use a decimal comma; English text is returned unchanged."""
    return text.replace(".", ",") if lang == "fr" else text


def decimal_comma_axis(axis, decimals):
    axis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:.{decimals}f}".replace(".", ",")))

TABLES = [  # (output name, source, what it is)
    ("table1_replication.md", "part_a/results/replication_table.md",
     "Report table 1: replication of Article 1 (runs A1 and A2, sensitivity checks)"),
    ("table2_quality.md", "part_b/results/quality_table.md",
     "Report table 2: detection quality overall and per anomaly kind (RQ1)"),
    ("table3_cost.md", "part_b/results/cost_table.md",
     "Report table 3: computational cost per method (RQ2)"),
    ("table4_integration.md", "part_b/results/integration_table.md",
     "Report table 4: integration into the prototype (RQ3)"),
    ("supplement_window_shares.md", "part_b/results/window_shares.md",
     "Supplement: share of anomalous windows per kind and window length"),
    ("supplement_tuning_steps.md", "part_b/results/tuning_steps.md",
     "Supplement: tuning on the validation part"),
    ("table5_skab_quality.md", "skab/results/quality_table.md",
     "Report table 5: SKAB extension, detection quality on the test files (entry 17)"),
    ("supplement_skab_windows.md", "skab/results/window_shares.md",
     "Supplement: SKAB windows and share of anomalous windows"),
    ("supplement_skab_tuning_steps.md", "skab/results/tuning_steps.md",
     "Supplement: SKAB tuning on the validation files"),
    ("supplement_ae_spread_diagnosis.md", "part_a/results/ae_spread_diagnosis.txt",
     "Supplement: diagnostic of the Autoencoder's spread over seeds in run A1 (section 9, entry 7)"),
]
A2_BLOCK = 46  # run A2: 5 consecutive blocks of 46 Normal rows (section 9, entry 1)


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
        "axes.titlesize": 10.5, "axes.titlecolor": INK, "text.color": INK,
        "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE, "svg.hashsalt": "ida",
    })


def save(fig, out, name):
    meta = {"Software": None}
    fig.savefig(out / f"{name}.png", dpi=300, bbox_inches="tight", metadata=meta)
    fig.savefig(out / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def fig_pipeline(out, lang="en"):
    """Data flow of the study, as the report's Method section describes it. No data file:
    the streaming pipeline writes the Delta table, the detectors read it afterwards as batch."""
    t = TEXT[lang]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.set_xlim(0, 11.0)
    ax.set_ylim(-0.1, 4.7)
    ax.axis("off")
    xs, w, h = [1.6, 4.25, 6.9, 9.55], 2.35, 1.1
    title_line, sub_line, gap = 0.18, 0.155, 0.08  # text line heights in data units
    rows = [(3.55, t["pipe_top"], t["pipe_bands"][0]), (1.3, t["pipe_bottom"], t["pipe_bands"][1])]
    arrow = dict(arrowstyle="-|>", color=INK_2, lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=9)
    for yc, boxes, band in rows:
        ax.add_patch(matplotlib.patches.FancyBboxPatch(
            (0.35, yc - 0.72), 10.45, 1.72, boxstyle="round,pad=0,rounding_size=0.08",
            facecolor="#f6f5f2", edgecolor=GRID, lw=0.8))
        ax.text(10.65, yc + 0.8, band, ha="right", va="center", fontsize=8, color=INK_2,
                fontweight="bold")
        for x, (title, sub) in zip(xs, boxes):
            ax.add_patch(matplotlib.patches.FancyBboxPatch(
                (x - w / 2, yc - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                facecolor=SURFACE, edgecolor=INK_2, lw=0.9))
            th = title_line * (title.count("\n") + 1)
            sh = sub_line * (sub.count("\n") + 1) + gap if sub else 0
            ax.text(x, yc + (th + sh) / 2 - th / 2, title, ha="center", va="center",
                    fontsize=8, fontweight="bold", linespacing=1.15)
            if sub:
                ax.text(x, yc - (th + sh) / 2 + (sh - gap) / 2, sub, ha="center", va="center",
                        fontsize=6.8, color=INK_2, linespacing=1.15)
        for x0, x1 in zip(xs, xs[1:]):
            ax.annotate("", (x1 - w / 2, yc), (x0 + w / 2, yc), arrowprops=arrow)
    top, bottom = rows[0][0], rows[1][0]
    # Delta table to "read the table": down, left through the gap between the bands, down.
    mid = (top - 0.72 + bottom + 1.0) / 2
    ax.plot([xs[3], xs[3], xs[0]], [top - h / 2, mid, mid], color=INK_2, lw=1.0,
            solid_capstyle="butt")
    ax.annotate("", (xs[0], bottom + h / 2), (xs[0], mid), arrowprops=arrow)
    # Labels file: around the pipeline, from the simulator to the evaluation.
    ax.plot([xs[0] - w / 2, 0.12, 0.12, xs[3]], [top, top, 0.3, 0.3], color=INK_2, lw=1.0,
            linestyle=(0, (4, 3)))
    ax.annotate("", (xs[3], bottom - h / 2), (xs[3], 0.3), arrowprops=arrow)
    ax.text((0.12 + xs[3]) / 2, 0.1, t["pipe_labels"], ha="center", va="center", fontsize=7,
            color=INK_2, fontstyle="italic")
    save(fig, out, "fig1_pipeline_architecture" + t["suffix"])


def fig_recall(root, out, lang="en"):
    runs = pd.read_csv(root / "part_b/results/test_runs.csv")
    rows = []
    for (m, s), g in runs.groupby(["method", "setting"]):
        for k, _ in KINDS:
            rows.append({"method": m, "setting": s, "kind": k,
                         "recall_mean": g[f"recall_{k}"].mean(),
                         "recall_sd": g[f"recall_{k}"].std(ddof=1)})
    data = pd.DataFrame(rows)
    t = TEXT[lang]
    if lang == "en":
        data.to_csv(out / "fig2_recall_per_kind.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    width = 0.26
    x = np.arange(len(KINDS))
    for ax, setting, title in zip(axes, ["default", "chosen"], t["recall_titles"]):
        for i, m in enumerate(METHODS):
            d = data[(data.method == m) & (data.setting == setting)].set_index("kind").loc[[k for k, _ in KINDS]]
            pos = x + (i - 1) * width
            ax.bar(pos, d.recall_mean, width - 0.02, color=COLORS[m], label=t["methods"][m],
                   edgecolor=SURFACE, linewidth=1)
            ax.errorbar(pos, d.recall_mean, yerr=d.recall_sd, fmt="none", ecolor=INK_2,
                        elinewidth=0.8, capsize=2)
            sub = d.loc["subtle_drift"]  # the comparison the figure is about: label it
            ax.annotate(num(f"{sub.recall_mean:.2f}", lang),(pos[2], sub.recall_mean + sub.recall_sd),
                        xytext=((i - 1) * 3, 3), textcoords="offset points", ha="center",
                        va="bottom", fontsize=7.5, color=INK)  # fanned out so neighbours do not touch
        ax.set_xticks(x, [t["kinds"][k] for k, _ in KINDS])
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.set_ylim(0, 1.08)
        ax.yaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        if lang == "fr":
            decimal_comma_axis(ax.yaxis, 1)
    axes[0].set_ylabel(t["recall_ylabel"])
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.07))
    save(fig, out, "fig2_recall_per_kind" + t["suffix"])


def per_seed_cost(root):
    """Same aggregation as part_b/cost.py: per seed, mean of the two sensor models."""
    c = pd.read_csv(root / "part_b/results/cost_runs.csv")
    return c.groupby(["method", "seed"]).agg(infer_ms=("infer_ms_median", "mean")).reset_index()


def fig_quality_cost(root, out, lang="en"):
    runs = pd.read_csv(root / "part_b/results/test_runs.csv")
    q = runs[runs.setting == "chosen"].groupby("method").auc_pr.agg(["mean", lambda s: s.std(ddof=1)])
    q.columns = ["auc_pr_mean", "auc_pr_sd"]
    c = per_seed_cost(root).groupby("method").infer_ms.agg(["mean", lambda s: s.std(ddof=1)])
    c.columns = ["infer_ms_mean", "infer_ms_sd"]
    data = q.join(c).loc[METHODS].reset_index()
    t = TEXT[lang]
    if lang == "en":
        data.to_csv(out / "fig3_quality_vs_inference.csv", index=False)

    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for r in data.itertuples():
        ax.errorbar(r.infer_ms_mean, r.auc_pr_mean, xerr=r.infer_ms_sd, yerr=r.auc_pr_sd,
                    fmt="o", markersize=7, color=COLORS[r.method], ecolor=COLORS[r.method],
                    elinewidth=1, capsize=2, markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.annotate(t["methods"][r.method] + "\n"
                    + num(f"{r.infer_ms_mean:.2f} ms, AUC-PR {r.auc_pr_mean:.3f}", lang),
                    (r.infer_ms_mean, r.auc_pr_mean),
                    xytext=(LABEL_SIDE[r.method][0], LABEL_SIDE[r.method][1]),
                    textcoords="offset points", ha=LABEL_SIDE[r.method][2],
                    va=LABEL_SIDE[r.method][3],
                    fontsize=8.5, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(0.002, 6)  # room on the left for the Z-score label
    ticks = [0.003, 0.01, 0.03, 0.1, 0.3, 1, 3]
    ax.set_xticks(ticks, [num(f"{v:g}", lang) for v in ticks])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_ylim(0.6, 0.8)
    if lang == "fr":
        decimal_comma_axis(ax.yaxis, 3)
    ax.set_xlabel(t["cost_xlabel"])
    ax.set_ylabel(t["cost_ylabel"])
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    save(fig, out, "fig3_quality_vs_inference" + t["suffix"])


def copy_tables(root, out):
    for name, src, what in TABLES:
        text = (root / src).read_text(encoding="utf-8")
        head = (f"<!-- {what}. Copied from experiments/{src} by make_report_assets.py; "
                f"do not edit here. -->\n\n")
        if name == "table3_cost.md":
            text += first_model_note(root)
        if src.endswith(".txt"):  # plain-text output: keep its layout
            text = f"```text\n{text.rstrip()}\n```\n"
        (out / "tables" / name).write_text(head + text, encoding="utf-8")


def a2_blocks(root, out):
    """Run A2: false alarms per held-out block of Normal rows, from part_a/results/runs.csv."""
    runs = pd.read_csv(root / "part_a/results/runs.csv")
    a2 = runs[runs.run == "A2"]
    lines = ["<!-- Supplement: run A2 false alarms per held-out block of Normal rows. Computed from "
             "experiments/part_a/results/runs.csv by make_report_assets.py; do not edit here. -->", "",
             "# Run A2: false alarms per held-out block of Normal rows", "",
             f"Each block holds {A2_BLOCK} consecutive Normal rows (row numbers counted from 1 in file "
             "order) and is tested by the model trained on the other four blocks. False alarms: "
             "Normal rows of the block flagged, mean over seeds 0 to 9 for Isolation Forest and the "
             "Autoencoder (Z-score has no seed). Rate: false alarms divided by the block's rows.", "",
             "| Method | Block | Rows | False alarms | False-alarm rate |", "|---|---|---|---|---|"]
    for m in METHODS:
        g = a2[a2.method == m]
        for fold, f in g.groupby("fold"):
            b = int(fold)
            fp = f.FP.mean()
            lines.append(f"| {m} | {b + 1} | {b * A2_BLOCK + 1} to {(b + 1) * A2_BLOCK} | "
                         f"{fp:.1f} | {fp / A2_BLOCK:.4f} |")
        lines.append(f"| {m} | all | 1 to {5 * A2_BLOCK} | {g.groupby('fold').FP.mean().sum():.1f} | "
                     f"{g.groupby('fold').FP.mean().sum() / (5 * A2_BLOCK):.4f} |")
    (out / "tables" / "supplement_a2_false_alarms_per_block.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")


def per_seed(root, out):
    """Per-seed values on the test part, to judge whether a difference between methods points
    the same way in every seed. Computed from
    part_b/results/test_runs.csv; no new run."""
    runs = pd.read_csv(root / "part_b/results/test_runs.csv")
    rows = [("auc_pr", "chosen", "AUC-PR"), ("f1", "default", "F1"), ("f1", "chosen", "F1"),
            ("recall_subtle_drift", "default", "Recall, subtle drift"),
            ("recall_subtle_drift", "chosen", "Recall, subtle drift"),
            ("false_alarm_rate", "default", "False-alarm rate"),
            ("false_alarm_rate", "chosen", "False-alarm rate")]
    seeds = sorted(runs.seed.unique())
    lines = ["<!-- Supplement: per-seed values on the test part. Computed from "
             "experiments/part_b/results/test_runs.csv by make_report_assets.py; do not edit here. -->",
             "", "# Per-seed values on the test part (simulated data, window length 40)", "",
             "Model seed = simulator seed, so the three methods are paired within a seed. "
             "Order: methods from highest to lowest value in that seed. AUC-PR is per sensor, "
             "then averaged; the other measures pool both sensors.", "",
             "| Measure | Settings | Seed | Z-score | Isolation Forest | Autoencoder | Order |",
             "|---|---|---|---|---|---|---|"]
    for col, setting, label in rows:
        t = runs[runs.setting == setting].pivot(index="seed", columns="method", values=col)[METHODS]
        for sd in seeds:
            v = t.loc[sd]
            order = " > ".join(v.sort_values(ascending=False, kind="stable").index)
            if v.nunique() < len(v):
                order += " (tie)"
            lines.append(f"| {label} | {setting} | {sd} | " + " | ".join(f"{x:.3f}" for x in v)
                         + f" | {order} |")
    (out / "tables" / "supplement_per_seed.md").write_text("\n".join(lines) + "\n",
                                                           encoding="utf-8")


def first_model_note(root):
    """The Autoencoder's first model in each process includes torch's one-time start-up."""
    c = pd.read_csv(root / "part_b/results/cost_runs.csv")
    ae = c[c.method == "Autoencoder"]
    first, second = ae[ae.sensor == "temperature"].train_s, ae[ae.sensor == "vibration"].train_s
    return ("\nNote added when collecting (from `cost_runs.csv`): in each Autoencoder process the "
            f"first model trained (temperature) took {first.min():.2f} to {first.max():.2f} s and "
            f"the second (vibration) {second.min():.2f} to {second.max():.2f} s. The first "
            "training includes torch's one-time start-up, about 0.5 s.\n")


def environment(root, out):
    a = json.loads((root / "part_a/results/run_meta.json").read_text())["environment"]
    cost = json.loads((root / "part_b/results/cost_meta.json").read_text())
    lines = ["# Hardware and software", "",
             f"- Host: {cost['host']}.",
             f"- CPU seen in the containers: {', '.join(cost['hardware']['cpu_model'])}; "
             f"WSL2 virtual machine memory {cost['hardware']['vm_mem_total_kb'] / 2**20:.1f} GiB.",
             f"- Platform in the containers: {a['platform']}.",
             f"- Part A and Part B detectors: Python {a['python']}, numpy {a['numpy']}, pandas "
             f"{a['pandas']}, scikit-learn {a['scikit-learn']}, torch {a['torch']}, 1 thread.",
             "- Container limits: Part A, windows, tuning, test and cost runs 2 CPUs and 2 GB "
             f"(cost run cgroup: cpu.max `{cost['hardware']['cgroup_cpu.max']}`, memory.max "
             f"`{cost['hardware']['cgroup_memory.max']}`); pipeline limits in "
             "`part_b/data/runs/environment-pipeline.json`.",
             "- Seeds: Part A 0 to 9; Part B simulator seed = model seed = 0, 1, 2.",
             "- Sources: `part_a/results/run_meta.json`, `part_b/results/tuning_meta.json`, "
             "`test_meta.json`, `cost_meta.json`, `part_b/data/runs/windows-meta.json`.", ""]
    (out / "environment.md").write_text("\n".join(lines), encoding="utf-8")


def readme(out):
    lines = ["# Final tables and figures for the report", "",
             "Written by `experiments/make_report_assets.py` from the part folders. "
             "Do not edit these files; change the source and re-run the script.", "",
             "## Tables", ""]
    lines += [f"- `tables/{n}`: {w}. Source: `experiments/{s}`." for n, s, w in TABLES]
    lines += ["- `tables/supplement_a2_false_alarms_per_block.md`: Supplement: run A2 false alarms "
              "per held-out block of Normal rows. Computed from `experiments/part_a/results/runs.csv`."]
    lines += ["- `tables/supplement_per_seed.md`: Supplement: per-seed values on the test part "
              "(simulated data), to check whether differences between methods point the same way "
              "in every seed. Computed from `experiments/part_b/results/test_runs.csv`."]
    lines += ["", "## Figures", "",
              "Figure files carry the figure numbers of the report.", "",
              "- `figures/fig1_pipeline_architecture.png` (and `.svg`): data flow of the study, "
              "from the simulator through the streaming pipeline to the Delta table, then the "
              "batch detectors. A diagram; it has no data file.",
              "- `figures/fig2_recall_per_kind.png` (and `.svg`, data in `.csv`): recall per "
              "anomaly kind on the test part, mean and standard deviation over 3 seeds, at "
              "Article 1's default settings and at the chosen settings. Source: "
              "`part_b/results/test_runs.csv`.",
              "- `figures/fig3_quality_vs_inference.png` (and `.svg`, data in `.csv`): AUC-PR on "
              "the test part against inference time per 1,000 windows, chosen settings, mean "
              "and standard deviation over 3 seeds. The y-axis starts at 0.6. Sources: "
              "`part_b/results/test_runs.csv`, `part_b/results/cost_runs.csv`.",
              "- `figures/*_fr.png` (and `.svg`): the same three figures with French labels and "
              "decimal commas, for the French report. Same data.", "",
              "## Other", "", "- `environment.md`: hardware, versions, limits and seeds.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root, out = Path(args.root), Path(args.out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    style()
    copy_tables(root, out)
    a2_blocks(root, out)
    per_seed(root, out)
    for lang in TEXT:
        fig_pipeline(out / "figures", lang)
        fig_recall(root, out / "figures", lang)
        fig_quality_cost(root, out / "figures", lang)
    environment(root, out)
    readme(out)
    print("written:", sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()))


if __name__ == "__main__":
    main()
