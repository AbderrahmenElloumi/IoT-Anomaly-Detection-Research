<!-- Supplement: tuning on the validation part. Copied from experiments/part_b/results/tuning_steps.md by make_report_assets.py; do not edit here. -->

# Tuning on the validation part

Protocol section 4.3 and section 9, entry 15. Validation part only; the test part was not read.

## Step 1a: AUC-PR above chance, mean over 3 seeds and 2 sensors

| method | structural | length | auc_pr_above_chance |
|---|---|---|---|
| Autoencoder | 2 | 10 | 0.4640 |
| Autoencoder | 2 | 20 | 0.5373 |
| Autoencoder | 2 | 40 | 0.6578 |
| Autoencoder | 3 | 10 | 0.4145 |
| Autoencoder | 3 | 20 | 0.5063 |
| Autoencoder | 3 | 40 | 0.6182 |
| Autoencoder | 4 | 10 | 0.4508 |
| Autoencoder | 4 | 20 | 0.5501 |
| Autoencoder | 4 | 40 | 0.6199 |
| Isolation Forest | 100 | 10 | 0.6048 |
| Isolation Forest | 100 | 20 | 0.6619 |
| Isolation Forest | 100 | 40 | 0.7310 |
| Isolation Forest | 200 | 10 | 0.6086 |
| Isolation Forest | 200 | 20 | 0.6717 |
| Isolation Forest | 200 | 40 | 0.7313 |
| Isolation Forest | 50 | 10 | 0.5883 |
| Isolation Forest | 50 | 20 | 0.6522 |
| Isolation Forest | 50 | 40 | 0.7345 |
| Z-score | count-2.0 | 10 | 0.6109 |
| Z-score | count-2.0 | 20 | 0.6644 |
| Z-score | count-2.0 | 40 | 0.6801 |
| Z-score | count-2.5 | 10 | 0.5048 |
| Z-score | count-2.5 | 20 | 0.5532 |
| Z-score | count-2.5 | 40 | 0.6193 |
| Z-score | count-3.0 | 10 | 0.4489 |
| Z-score | count-3.0 | 20 | 0.4890 |
| Z-score | count-3.0 | 40 | 0.5621 |
| Z-score | max | 10 | 0.5554 |
| Z-score | max | 20 | 0.6054 |
| Z-score | max | 40 | 0.6915 |
| Z-score | mean | 10 | 0.6313 |
| Z-score | mean | 20 | 0.6774 |
| Z-score | mean | 40 | 0.7334 |

## Step 1b: best structural setting per method and length

| method | length | structural | auc_pr_above_chance |
|---|---|---|---|
| Autoencoder | 10 | 2 | 0.4640 |
| Autoencoder | 20 | 4 | 0.5501 |
| Autoencoder | 40 | 2 | 0.6578 |
| Isolation Forest | 10 | 200 | 0.6086 |
| Isolation Forest | 20 | 200 | 0.6717 |
| Isolation Forest | 40 | 50 | 0.7345 |
| Z-score | 10 | mean | 0.6313 |
| Z-score | 20 | mean | 0.6774 |
| Z-score | 40 | mean | 0.7334 |

Mean over the three methods, per length:

| length | auc_pr_above_chance |
|---|---|
| 10.0000 | 0.5680 |
| 20.0000 | 0.6331 |
| 40.0000 | 0.7086 |

Chosen window length: **40**.

## Step 2: F1 (both sensors pooled), mean over 3 seeds, at the chosen length

| method | structural | cutoff | f1 |
|---|---|---|---|
| Autoencoder | 2 | 90.0000 | 0.5074 |
| Autoencoder | 2 | 95.0000 | 0.5705 |
| Autoencoder | 2 | 99.0000 | 0.6156 |
| Autoencoder | 3 | 90.0000 | 0.4718 |
| Autoencoder | 3 | 95.0000 | 0.5615 |
| Autoencoder | 3 | 99.0000 | 0.5972 |
| Autoencoder | 4 | 90.0000 | 0.4571 |
| Autoencoder | 4 | 95.0000 | 0.5424 |
| Autoencoder | 4 | 99.0000 | 0.6294 |
| Isolation Forest | 100 | 0.0100 | 0.6849 |
| Isolation Forest | 100 | 0.0500 | 0.6122 |
| Isolation Forest | 100 | 0.1000 | 0.5001 |
| Isolation Forest | 200 | 0.0100 | 0.6905 |
| Isolation Forest | 200 | 0.0500 | 0.6139 |
| Isolation Forest | 200 | 0.1000 | 0.4972 |
| Isolation Forest | 50 | 0.0100 | 0.6990 |
| Isolation Forest | 50 | 0.0500 | 0.6275 |
| Isolation Forest | 50 | 0.1000 | 0.5036 |
| Z-score | count-2.0 | 2.0000 | 0.4547 |
| Z-score | count-2.5 | 2.5000 | 0.6293 |
| Z-score | count-3.0 | 3.0000 | 0.6450 |
| Z-score | max | 2.0000 | 0.4547 |
| Z-score | max | 2.5000 | 0.6293 |
| Z-score | max | 3.0000 | 0.6450 |
| Z-score | mean | 2.0000 | 0.6901 |
| Z-score | mean | 2.5000 | 0.6649 |
| Z-score | mean | 3.0000 | 0.6446 |

## Chosen settings

- Z-score: structural `mean`, cut-off `2.0`
- Isolation Forest: structural `50`, cut-off `0.01`
- Autoencoder: structural `2`, cut-off `99.0`
