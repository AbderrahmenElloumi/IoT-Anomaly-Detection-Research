<!-- Report table 2: detection quality overall and per anomaly kind (RQ1). Copied from experiments/part_b/results/quality_table.md by make_report_assets.py; do not edit here. -->

# Detection quality on the test part (RQ1)

Window length 40 (chosen on validation). Mean ± standard deviation (n − 1) over 3 seeds. ROC-AUC and AUC-PR: per sensor, then averaged over the two sensors. Precision, recall, F1, false-alarm rate and recall per kind: both sensors pooled. Protocol section 4.3 and section 9, entries 13 and 15.

## Overall

| Method | Settings | Structural | Cut-off | ROC-AUC | AUC-PR | Precision | Recall | F1 | False-alarm rate |
|---|---|---|---|---|---|---|---|---|---|
| Z-score | default | max | 3.0 | 0.828 ± 0.016 | 0.705 ± 0.026 | 0.678 ± 0.047 | 0.606 ± 0.047 | 0.638 ± 0.016 | 0.032 ± 0.004 |
| Z-score | chosen | mean | 2.0 | 0.815 ± 0.018 | 0.698 ± 0.028 | 0.994 ± 0.011 | 0.556 ± 0.047 | 0.712 ± 0.036 | 0.000 ± 0.001 |
| Isolation Forest | default | 100 | 0.1 | 0.827 ± 0.018 | 0.707 ± 0.022 | 0.412 ± 0.020 | 0.661 ± 0.016 | 0.507 ± 0.011 | 0.105 ± 0.010 |
| Isolation Forest | chosen | 50 | 0.01 | 0.831 ± 0.014 | 0.710 ± 0.012 | 0.898 ± 0.034 | 0.586 ± 0.039 | 0.709 ± 0.034 | 0.008 ± 0.003 |
| Autoencoder | default | 3 | 90.0 | 0.806 ± 0.014 | 0.679 ± 0.015 | 0.357 ± 0.043 | 0.663 ± 0.007 | 0.463 ± 0.039 | 0.134 ± 0.010 |
| Autoencoder | chosen | 2 | 99.0 | 0.825 ± 0.026 | 0.689 ± 0.028 | 0.856 ± 0.056 | 0.564 ± 0.031 | 0.679 ± 0.007 | 0.011 ± 0.004 |

## Recall per anomaly kind

| Method | Settings | Spike (global) | Strong drift (global) | Subtle drift (subtle) |
|---|---|---|---|---|
| Z-score | default | 1.000 ± 0.000 | 0.990 ± 0.017 | 0.106 ± 0.014 |
| Z-score | chosen | 1.000 ± 0.000 | 0.980 ± 0.034 | 0.000 ± 0.000 |
| Isolation Forest | default | 1.000 ± 0.000 | 0.990 ± 0.017 | 0.227 ± 0.059 |
| Isolation Forest | chosen | 1.000 ± 0.000 | 0.990 ± 0.017 | 0.057 ± 0.036 |
| Autoencoder | default | 1.000 ± 0.000 | 0.980 ± 0.034 | 0.236 ± 0.096 |
| Autoencoder | chosen | 1.000 ± 0.000 | 0.971 ± 0.051 | 0.027 ± 0.023 |

Anomalous test windows per kind (both sensors): seed 0: spike 24, strong drift 34, subtle drift 49, mixed 1; seed 1: spike 16, strong drift 34, subtle drift 31, mixed 3; seed 2: spike 18, strong drift 35, subtle drift 51, mixed 1. Mixed windows count as anomalous in the overall table and are left out of recall per kind (entry 13).

Injected anomalies with windows in both the validation and the test part: seed 0: 0, seed 1: 0, seed 2: 0.
