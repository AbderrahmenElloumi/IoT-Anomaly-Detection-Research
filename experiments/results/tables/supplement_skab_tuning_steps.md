<!-- Supplement: SKAB tuning on the validation files. Copied from experiments/skab/results/tuning_steps.md by make_report_assets.py; do not edit here. -->

# SKAB: tuning on the validation files

Protocol section 9, entries 15 and 17. Validation files only; the test files were not read.

## Step 1a: AUC-PR above chance, mean over 3 seeds and 2 sensors

| method | structural | length | auc_pr_above_chance |
|---|---|---|---|
| Autoencoder | 2 | 10 | 0.1301 |
| Autoencoder | 2 | 20 | 0.1262 |
| Autoencoder | 2 | 40 | 0.1228 |
| Autoencoder | 3 | 10 | 0.1381 |
| Autoencoder | 3 | 20 | 0.1272 |
| Autoencoder | 3 | 40 | 0.1456 |
| Autoencoder | 4 | 10 | 0.1366 |
| Autoencoder | 4 | 20 | 0.1309 |
| Autoencoder | 4 | 40 | 0.1363 |
| Isolation Forest | 100 | 10 | 0.1434 |
| Isolation Forest | 100 | 20 | 0.1673 |
| Isolation Forest | 100 | 40 | 0.2090 |
| Isolation Forest | 200 | 10 | 0.1389 |
| Isolation Forest | 200 | 20 | 0.1647 |
| Isolation Forest | 200 | 40 | 0.2054 |
| Isolation Forest | 50 | 10 | 0.1445 |
| Isolation Forest | 50 | 20 | 0.1625 |
| Isolation Forest | 50 | 40 | 0.2118 |
| Z-score | count-2.0 | 10 | 0.0847 |
| Z-score | count-2.0 | 20 | 0.0950 |
| Z-score | count-2.0 | 40 | 0.1053 |
| Z-score | count-2.5 | 10 | 0.0767 |
| Z-score | count-2.5 | 20 | 0.0873 |
| Z-score | count-2.5 | 40 | 0.1027 |
| Z-score | count-3.0 | 10 | 0.0723 |
| Z-score | count-3.0 | 20 | 0.0761 |
| Z-score | count-3.0 | 40 | 0.0886 |
| Z-score | max | 10 | 0.1239 |
| Z-score | max | 20 | 0.1452 |
| Z-score | max | 40 | 0.1852 |
| Z-score | mean | 10 | 0.1537 |
| Z-score | mean | 20 | 0.1651 |
| Z-score | mean | 40 | 0.2028 |

## Step 1b: best structural setting per method and length

| method | length | structural | auc_pr_above_chance |
|---|---|---|---|
| Autoencoder | 10 | 3 | 0.1381 |
| Autoencoder | 20 | 4 | 0.1309 |
| Autoencoder | 40 | 3 | 0.1456 |
| Isolation Forest | 10 | 50 | 0.1445 |
| Isolation Forest | 20 | 100 | 0.1673 |
| Isolation Forest | 40 | 50 | 0.2118 |
| Z-score | 10 | mean | 0.1537 |
| Z-score | 20 | mean | 0.1651 |
| Z-score | 40 | mean | 0.2028 |

Mean over the three methods, per length:

| length | auc_pr_above_chance |
|---|---|
| 10.0000 | 0.1455 |
| 20.0000 | 0.1544 |
| 40.0000 | 0.1867 |

Chosen window length: **40**.

## Step 2: F1 (both sensors pooled), mean over 3 seeds, at the chosen length

| method | structural | cutoff | f1 |
|---|---|---|---|
| Autoencoder | 2 | 90.0000 | 0.3121 |
| Autoencoder | 2 | 95.0000 | 0.2240 |
| Autoencoder | 2 | 99.0000 | 0.1407 |
| Autoencoder | 3 | 90.0000 | 0.3091 |
| Autoencoder | 3 | 95.0000 | 0.2387 |
| Autoencoder | 3 | 99.0000 | 0.1183 |
| Autoencoder | 4 | 90.0000 | 0.2978 |
| Autoencoder | 4 | 95.0000 | 0.2254 |
| Autoencoder | 4 | 99.0000 | 0.1196 |
| Isolation Forest | 100 | 0.0100 | 0.1019 |
| Isolation Forest | 100 | 0.0500 | 0.2632 |
| Isolation Forest | 100 | 0.1000 | 0.3733 |
| Isolation Forest | 200 | 0.0100 | 0.0933 |
| Isolation Forest | 200 | 0.0500 | 0.2603 |
| Isolation Forest | 200 | 0.1000 | 0.3701 |
| Isolation Forest | 50 | 0.0100 | 0.0952 |
| Isolation Forest | 50 | 0.0500 | 0.2602 |
| Isolation Forest | 50 | 0.1000 | 0.3711 |
| Z-score | count-2.0 | 2.0000 | 0.2820 |
| Z-score | count-2.5 | 2.5000 | 0.2409 |
| Z-score | count-3.0 | 3.0000 | 0.2049 |
| Z-score | max | 2.0000 | 0.2820 |
| Z-score | max | 2.5000 | 0.2409 |
| Z-score | max | 3.0000 | 0.2049 |
| Z-score | mean | 2.0000 | 0.1564 |
| Z-score | mean | 2.5000 | 0.1226 |
| Z-score | mean | 3.0000 | 0.0726 |

## Chosen settings

- Z-score: structural `mean`, cut-off `2.0`
- Isolation Forest: structural `50`, cut-off `0.1`
- Autoencoder: structural `3`, cut-off `90.0`
