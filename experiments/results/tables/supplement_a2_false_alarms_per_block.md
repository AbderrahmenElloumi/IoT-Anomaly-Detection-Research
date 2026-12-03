<!-- Supplement: run A2 false alarms per held-out block of Normal rows. Computed from experiments/part_a/results/runs.csv by make_report_assets.py; do not edit here. -->

# Run A2: false alarms per held-out block of Normal rows

Each block holds 46 consecutive Normal rows (row numbers counted from 1 in file order) and is tested by the model trained on the other four blocks. False alarms: Normal rows of the block flagged, mean over seeds 0 to 9 for Isolation Forest and the Autoencoder (Z-score has no seed). Rate: false alarms divided by the block's rows.

| Method | Block | Rows | False alarms | False-alarm rate |
|---|---|---|---|---|
| Z-score | 1 | 1 to 46 | 1.0 | 0.0217 |
| Z-score | 2 | 47 to 92 | 4.0 | 0.0870 |
| Z-score | 3 | 93 to 138 | 6.0 | 0.1304 |
| Z-score | 4 | 139 to 184 | 1.0 | 0.0217 |
| Z-score | 5 | 185 to 230 | 0.0 | 0.0000 |
| Z-score | all | 1 to 230 | 12.0 | 0.0522 |
| Isolation Forest | 1 | 1 to 46 | 3.2 | 0.0696 |
| Isolation Forest | 2 | 47 to 92 | 7.1 | 0.1543 |
| Isolation Forest | 3 | 93 to 138 | 11.2 | 0.2435 |
| Isolation Forest | 4 | 139 to 184 | 0.5 | 0.0109 |
| Isolation Forest | 5 | 185 to 230 | 5.0 | 0.1087 |
| Isolation Forest | all | 1 to 230 | 27.0 | 0.1174 |
| Autoencoder | 1 | 1 to 46 | 5.5 | 0.1196 |
| Autoencoder | 2 | 47 to 92 | 6.1 | 0.1326 |
| Autoencoder | 3 | 93 to 138 | 11.9 | 0.2587 |
| Autoencoder | 4 | 139 to 184 | 2.7 | 0.0587 |
| Autoencoder | 5 | 185 to 230 | 4.6 | 0.1000 |
| Autoencoder | all | 1 to 230 | 30.8 | 0.1339 |
