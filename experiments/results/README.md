# Final tables and figures for the report

Written by `experiments/make_report_assets.py` from the part folders. Do not edit these files; change the source and re-run the script.

## Tables

- `tables/table1_replication.md`: Report table 1: replication of Article 1 (runs A1 and A2, sensitivity checks). Source: `experiments/part_a/results/replication_table.md`.
- `tables/table2_quality.md`: Report table 2: detection quality overall and per anomaly kind (RQ1). Source: `experiments/part_b/results/quality_table.md`.
- `tables/table3_cost.md`: Report table 3: computational cost per method (RQ2). Source: `experiments/part_b/results/cost_table.md`.
- `tables/table4_integration.md`: Report table 4: integration into the prototype (RQ3). Source: `experiments/part_b/results/integration_table.md`.
- `tables/supplement_window_shares.md`: Supplement: share of anomalous windows per kind and window length. Source: `experiments/part_b/results/window_shares.md`.
- `tables/supplement_tuning_steps.md`: Supplement: tuning on the validation part. Source: `experiments/part_b/results/tuning_steps.md`.
- `tables/table5_skab_quality.md`: Report table 5: SKAB extension, detection quality on the test files (entry 17). Source: `experiments/skab/results/quality_table.md`.
- `tables/supplement_skab_windows.md`: Supplement: SKAB windows and share of anomalous windows. Source: `experiments/skab/results/window_shares.md`.
- `tables/supplement_skab_tuning_steps.md`: Supplement: SKAB tuning on the validation files. Source: `experiments/skab/results/tuning_steps.md`.
- `tables/supplement_ae_spread_diagnosis.md`: Supplement: diagnostic of the Autoencoder's spread over seeds in run A1 (section 9, entry 7). Source: `experiments/part_a/results/ae_spread_diagnosis.txt`.
- `tables/supplement_a2_false_alarms_per_block.md`: Supplement: run A2 false alarms per held-out block of Normal rows. Computed from `experiments/part_a/results/runs.csv`.
- `tables/supplement_per_seed.md`: Supplement: per-seed values on the test part (simulated data), to check whether differences between methods point the same way in every seed. Computed from `experiments/part_b/results/test_runs.csv`.

## Figures

Figure files carry the figure numbers of the report.

- `figures/fig1_pipeline_architecture.png` (and `.svg`): data flow of the study, from the simulator through the streaming pipeline to the Delta table, then the batch detectors. A diagram; it has no data file.
- `figures/fig2_recall_per_kind.png` (and `.svg`, data in `.csv`): recall per anomaly kind on the test part, mean and standard deviation over 3 seeds, at Article 1's default settings and at the chosen settings. Source: `part_b/results/test_runs.csv`.
- `figures/fig3_quality_vs_inference.png` (and `.svg`, data in `.csv`): AUC-PR on the test part against inference time per 1,000 windows, chosen settings, mean and standard deviation over 3 seeds. The y-axis starts at 0.6. Sources: `part_b/results/test_runs.csv`, `part_b/results/cost_runs.csv`.
- `figures/*_fr.png` (and `.svg`): the same three figures with French labels and decimal commas, for the French report. Same data.

## Other

- `environment.md`: hardware, versions, limits and seeds.
