<!-- Report table 3: computational cost per method (RQ2). Copied from experiments/part_b/results/cost_table.md by make_report_assets.py; do not edit here. -->

# Computational cost per method (RQ2)

Chosen settings, window length 40. Mean ± standard deviation (n − 1) over 3 seeds. One container: 2 CPUs, 2 GB, 1 thread. Relative ranking on one laptop only; not production latency. Protocol section 4.4 and section 9, entry 16.

| Method | Settings | Training time, s (both sensors) | Inference, ms per 1,000 windows (one model) | Peak memory, MiB (total) | Peak memory above baseline, MiB | Model size, KiB (both sensors) |
|---|---|---|---|---|---|---|
| Z-score | mean, 2.0 | 0.001 ± 0.000 | 0.079 ± 0.006 | 166.2 ± 0.3 | 0.7 ± 0.1 | 1.6 ± 0.0 |
| Isolation Forest | 50, 0.01 | 0.067 ± 0.003 | 1.906 ± 0.021 | 185.5 ± 0.6 | 2.6 ± 0.1 | 1293.2 ± 33.7 |
| Autoencoder | 2, 99.0 | 2.084 ± 0.034 | 0.166 ± 0.005 | 394.9 ± 0.1 | 69.0 ± 0.0 | 8.5 ± 0.0 |

Training time: fitting the scaler and the model (for the Autoencoder also the training errors that set its cut-off), summed over the temperature and vibration models. Inference: scaling, scoring and flagging a batch of 1,000 windows (the sensor's test windows repeated in order); median of 10 repeats after one warm-up, then the mean of the two sensor models. Peak memory (total): the process's highest resident memory, libraries included; each method and seed ran in a fresh process that loaded only that method's libraries. Peak memory above baseline: the highest resident memory while training and scoring both sensor models, minus the level after loading libraries and data. Model size: scaler and model files on disk, both sensors.

Note added when collecting (from `cost_runs.csv`): in each Autoencoder process the first model trained (temperature) took 1.29 to 1.35 s and the second (vibration) 0.76 to 0.77 s. The first training includes torch's one-time start-up, about 0.5 s.
