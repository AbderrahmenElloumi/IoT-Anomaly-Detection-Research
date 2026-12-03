<!-- Supplement: per-seed values on the test part. Computed from experiments/part_b/results/test_runs.csv by make_report_assets.py; do not edit here. -->

# Per-seed values on the test part (simulated data, window length 40)

Model seed = simulator seed, so the three methods are paired within a seed. Order: methods from highest to lowest value in that seed. AUC-PR is per sensor, then averaged; the other measures pool both sensors.

| Measure | Settings | Seed | Z-score | Isolation Forest | Autoencoder | Order |
|---|---|---|---|---|---|---|
| AUC-PR | chosen | 0 | 0.682 | 0.720 | 0.713 | Isolation Forest > Autoencoder > Z-score |
| AUC-PR | chosen | 1 | 0.730 | 0.713 | 0.696 | Z-score > Isolation Forest > Autoencoder |
| AUC-PR | chosen | 2 | 0.682 | 0.696 | 0.658 | Isolation Forest > Z-score > Autoencoder |
| F1 | default | 0 | 0.653 | 0.505 | 0.474 | Z-score > Isolation Forest > Autoencoder |
| F1 | default | 1 | 0.640 | 0.498 | 0.420 | Z-score > Isolation Forest > Autoencoder |
| F1 | default | 2 | 0.621 | 0.519 | 0.495 | Z-score > Isolation Forest > Autoencoder |
| F1 | chosen | 0 | 0.707 | 0.682 | 0.685 | Z-score > Autoencoder > Isolation Forest |
| F1 | chosen | 1 | 0.750 | 0.746 | 0.680 | Z-score > Isolation Forest > Autoencoder |
| F1 | chosen | 2 | 0.679 | 0.698 | 0.671 | Isolation Forest > Z-score > Autoencoder |
| Recall, subtle drift | default | 0 | 0.122 | 0.245 | 0.265 | Autoencoder > Isolation Forest > Z-score |
| Recall, subtle drift | default | 1 | 0.097 | 0.161 | 0.129 | Isolation Forest > Autoencoder > Z-score |
| Recall, subtle drift | default | 2 | 0.098 | 0.275 | 0.314 | Autoencoder > Isolation Forest > Z-score |
| Recall, subtle drift | chosen | 0 | 0.000 | 0.041 | 0.041 | Isolation Forest > Autoencoder > Z-score (tie) |
| Recall, subtle drift | chosen | 1 | 0.000 | 0.032 | 0.000 | Isolation Forest > Z-score > Autoencoder (tie) |
| Recall, subtle drift | chosen | 2 | 0.000 | 0.098 | 0.039 | Isolation Forest > Autoencoder > Z-score |
| False-alarm rate | default | 0 | 0.030 | 0.116 | 0.141 | Autoencoder > Isolation Forest > Z-score |
| False-alarm rate | default | 1 | 0.037 | 0.098 | 0.138 | Autoencoder > Isolation Forest > Z-score |
| False-alarm rate | default | 2 | 0.030 | 0.101 | 0.123 | Autoencoder > Isolation Forest > Z-score |
| False-alarm rate | chosen | 0 | 0.000 | 0.011 | 0.010 | Isolation Forest > Autoencoder > Z-score |
| False-alarm rate | chosen | 1 | 0.001 | 0.006 | 0.015 | Autoencoder > Isolation Forest > Z-score |
| False-alarm rate | chosen | 2 | 0.000 | 0.006 | 0.007 | Autoencoder > Isolation Forest > Z-score |
