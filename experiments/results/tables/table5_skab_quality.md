<!-- Report table 5: SKAB extension, detection quality on the test files (entry 17). Copied from experiments/skab/results/quality_table.md by make_report_assets.py; do not edit here. -->

# SKAB: detection quality on the test files

Window length 40 (chosen on the validation files). Mean ± standard deviation (n − 1) over 3 seeds; each seed has its own split of the files. ROC-AUC and AUC-PR: per sensor, then averaged over the two sensors. Precision, recall, F1, false-alarm rate and recall per folder: both sensors pooled. Protocol section 9, entry 17. Not comparable with Part B's AUC-PR: the share of anomalous windows differs.

## Overall

| Method | Settings | Structural | Cut-off | ROC-AUC | AUC-PR | Share anomalous (AUC-PR chance) | Precision | Recall | F1 | False-alarm rate |
|---|---|---|---|---|---|---|---|---|---|---|
| Z-score | default | max | 3.0 | 0.539 ± 0.022 | 0.651 ± 0.030 | 0.597 ± 0.011 | 0.786 ± 0.056 | 0.113 ± 0.014 | 0.197 ± 0.022 | 0.045 ± 0.010 |
| Z-score | chosen | mean | 2.0 | 0.555 ± 0.014 | 0.662 ± 0.028 | 0.597 ± 0.011 | 0.926 ± 0.042 | 0.097 ± 0.015 | 0.175 ± 0.025 | 0.012 ± 0.007 |
| Isolation Forest | default | 100 | 0.1 | 0.525 ± 0.024 | 0.647 ± 0.032 | 0.597 ± 0.011 | 0.644 ± 0.071 | 0.202 ± 0.014 | 0.308 ± 0.024 | 0.166 ± 0.033 |
| Isolation Forest | chosen | 50 | 0.1 | 0.523 ± 0.027 | 0.644 ± 0.032 | 0.597 ± 0.011 | 0.638 ± 0.062 | 0.204 ± 0.006 | 0.309 ± 0.014 | 0.173 ± 0.036 |
| Autoencoder | default | 3 | 90.0 | 0.510 ± 0.029 | 0.642 ± 0.034 | 0.597 ± 0.011 | 0.675 ± 0.069 | 0.186 ± 0.040 | 0.291 ± 0.055 | 0.129 ± 0.015 |
| Autoencoder | chosen | 3 | 90.0 | 0.510 ± 0.029 | 0.642 ± 0.034 | 0.597 ± 0.011 | 0.675 ± 0.069 | 0.186 ± 0.040 | 0.291 ± 0.055 | 0.129 ± 0.015 |

## Recall per folder (description only)

| Method | Settings | valve1 | valve2 | other |
|---|---|---|---|---|
| Z-score | default | 0.023 ± 0.005 | 0.069 ± 0.040 | 0.248 ± 0.024 |
| Z-score | chosen | 0.011 ± 0.006 | 0.052 ± 0.026 | 0.227 ± 0.032 |
| Isolation Forest | default | 0.094 ± 0.031 | 0.112 ± 0.054 | 0.377 ± 0.018 |
| Isolation Forest | chosen | 0.096 ± 0.036 | 0.121 ± 0.066 | 0.378 ± 0.037 |
| Autoencoder | default | 0.081 ± 0.050 | 0.095 ± 0.014 | 0.357 ± 0.043 |
| Autoencoder | chosen | 0.081 ± 0.050 | 0.095 ± 0.014 | 0.357 ± 0.043 |

Anomalous test windows per folder (both sensors): seed 0: valve1 172, valve2 38, other 132; seed 1: valve1 176, valve2 40, other 134; seed 2: valve1 172, valve2 38, other 116.
