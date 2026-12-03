# IoT Anomaly Detection Research

[Version française](README.fr.md)

A comparison of three unsupervised anomaly detectors, **Z-score**, **Isolation Forest** and an **Autoencoder**, on temperature and vibration data from a resource-constrained streaming lakehouse prototype (Kafka, Spark Structured Streaming, Delta Lake) for predictive maintenance. The study also replicates the comparison of Rinaldi & Sary's paper (2026) and checks the methods on the real SKAB benchmark.

Course project for "Data Analytics for IoT" (IDS5), FST, November 2026. Author: Abderrahmen Elloumi. Supervised by Mr Moez Hizem.

- Report (English): [`report/report-en.pdf`](report/report-en.pdf)
- Report (French): [`report/report-fr.pdf`](report/report-fr.pdf)
- Research protocol, locked before any result, with its change log: [`docs/research-protocol.md`](docs/research-protocol.md)

## Research questions

- **RQ1, detection quality (measured).** How well does each method detect anomalies, overall and per anomaly kind (global versus subtle)?
- **RQ2, computational cost (measured).** Training time, inference time, memory and model size on the same laptop.
- **RQ3, integration cost (discussed).** How hard is each method to fit into the prototype's stack?

## Results in brief

- **Replication (Part A).** The main numbers of Rinaldi & Sary are reproduced on the CWRU bearing data. Their false-alarm rates are optimistic because the paper tests on its training rows, and the Autoencoder's weaker result most likely comes from an unreported scaling choice.
- **Own experiment (Part B).** Detection runs as batch jobs on Delta tables written by the prototype's streaming pipeline, with three seeds and settings tuned on a validation part only. The methods rank windows about equally well (ROC-AUC 0.81 to 0.83). All catch every spike and nearly every strong drift; none reliably catches a subtle drift that stays inside the normal range. They differ clearly in cost and integration effort, where Z-score is cheapest.
- **Real data (SKAB).** With two sensors, no method does much better than chance.
- The test separates the methods weakly, so the result is a table of trade-offs, not a winner.

Detection did not run on the stream: the detectors run as batch jobs on the tables the streaming pipeline produced.

## Repository layout

| Path | Content |
|---|---|
| `report/` | Final report, English and French (PDF). |
| `docs/research-protocol.md` | The protocol, locked on 2026-11-14, and every later change with its date and reason (section 9). |
| `experiments/part_a/` | Part A: replication of Rinaldi & Sary on CWRU (runs A1 as written and A2 corrected). |
| `experiments/part_b/` | Part B: pipeline runs, windows, detectors, tuning, test and cost measurement. |
| `experiments/skab/` | SKAB extension: windows, tuning and test on real data. |
| `experiments/results/` | Every table and figure used in the report, written only by `experiments/make_report_assets.py`. |
| `experiments/data/cwru/` | The CWRU feature file used by Part A (with its source and licence). |
| `factorypulse/v1.0.2-research.patch` | The simulator changes used in Part B, as a patch against FactoryPulse v1.0.2. |

## Simulator version

Part B uses the [FactoryPulse](https://github.com/AbderrahmenElloumi/FactoryPulse) prototype at release **v1.0.2** (commit `a1a0469`) with the patch [`factorypulse/v1.0.2-research.patch`](factorypulse/v1.0.2-research.patch) applied. The patch adds three things to the simulator and producer, and leaves the event contract unchanged:

- a sidecar labels file with the ground truth of every injected event (`run_id`, `event_id`, `anomaly_kind`, `anomaly_id`, `position`, `length`), written by the simulator with `--labels-out` and by the producer to MinIO under `labels/`;
- a new anomaly kind, subtle drift: a healthy reading plus an offset that grows linearly to 2 noise standard deviations over 40 to 80 readings, capped to the nominal range;
- settings for the anomaly share and the kind mix.

With default settings the simulator output is byte-identical to v1.0.2. To rebuild the exact simulator:

```sh
git clone https://github.com/AbderrahmenElloumi/FactoryPulse.git
cd FactoryPulse
git checkout v1.0.2
git apply ../IoT-Anomaly-Detection-Research/factorypulse/v1.0.2-research.patch
```

The run records in `experiments/part_b/data/runs/pipeline-seed-*.json` name the commit `58ea940` on a branch `research`. That commit is v1.0.2 with this patch (same git tree, `de5fc0ab`); it was not published.

## Reproducing the results

Every run is seeded and runs in Docker with pinned versions (`requirements.txt` in each folder), limited to 2 CPUs, 2 GB of memory and one thread. Hardware and versions of the recorded runs are in `experiments/results/environment.md`. Replace `<abs path>` with the absolute path of `experiments/`.

### Part A: replication on CWRU

```sh
cd experiments
docker build -t ida-part-a:1 part_a
docker run --rm --cpus=2 --memory=2g -v "<abs path>/data/cwru:/data:ro" -v "<abs path>/part_a/results:/out" ida-part-a:1 --data /data/feature_time_48k_2048_load_1.csv --out /out
docker run --rm -v "<abs path>/part_a:/w" --entrypoint python ida-part-a:1 /w/summarize.py --runs /w/results/runs.csv --out /w/results/replication_table.md
```

The full run takes about 16 seconds; two runs gave byte-identical `runs.csv`. The Autoencoder spread diagnostic: `diagnose_ae_spread.py` (same image, same data mount).

### Part B: pipeline and detectors

1. Put FactoryPulse (v1.0.2 with the patch, see above) next to this repository, in a folder named `FactoryPulse`, and follow its own setup.
2. Pipeline runs, one per seed (simulator, Kafka, Spark Structured Streaming, Delta table, batch merge, export of the table and the labels): `bash experiments/part_b/run_pipeline.sh 0 1 2`. The raw exports are not in this repository; the run records, logs and checksums are in `experiments/part_b/data/runs/`.
3. Build the image once with `docker build -t ida-part-b:2 experiments/part_b`. Its entry point is `python`, so each step runs as `docker run --rm --cpus=2 --memory=2g -v "<abs path>/part_b:/work" ida-part-b:2 <script> <arguments>`:
   - `build_windows.py --data data --seeds 0 1 2 --lengths 10 20 40` (the resulting windows are included in `data/windows/`);
   - `tune.py --windows data/windows --out results` (validation part only);
   - `evaluate_test.py --windows data/windows --results results` (one test run at the chosen settings);
   - `cost.py --windows data/windows --results results`;
   - `integration_facts.py sizes` and `integration_facts.py spark`.

### SKAB extension

SKAB is not included as raw data. Clone [`waico/SKAB`](https://github.com/waico/SKAB) at commit `b2c0d46c2971dcbfe71e26087b6d231998bb91c2`, then run these steps in the `ida-part-b:2` image with `experiments/skab/` mounted at `/work` and the SKAB clone mounted read-only (for example at `/skab`):

```sh
build_windows_skab.py --data /skab/data --out data --results results
tune_skab.py --windows data --out results
evaluate_test_skab.py --windows data --results results
```

### Report tables and figures

```sh
cd experiments
docker build -t ida-report:1 -f report.Dockerfile .
docker run --rm -v "<abs path>:/work" ida-report:1 make_report_assets.py --root . --out results
```

## Part A choices

Rinaldi & Sary leave several choices open. Each was fixed on 2026-11-14, before any result was produced, unless marked otherwise. Run A1 follows the paper as written; the "check" variants are reported next to it as sensitivity checks.

| Point | Choice |
|---|---|
| Rows the scaler is fitted on | A1: all 2,300 rows (the paper's sentence order). Check: the 230 Normal rows. |
| Random seeds | Seeds 0 to 9 for Isolation Forest and the Autoencoder. Mean ± sample standard deviation (n − 1) and seed 0 are reported. |
| Framework and versions | PyTorch 2.5.1 (CPU), scikit-learn 1.5.2, NumPy 2.1.3, pandas 2.2.3, Python 3.11 in Docker (`python:3.11-slim`). |
| Isolation Forest settings not named | scikit-learn defaults: `max_samples='auto'` (230 with 230 rows), `max_features=1.0`, `bootstrap=False`. Anomaly = `predict == -1`. |
| Autoencoder training details | Keras defaults mimicked in PyTorch: Glorot-uniform weights, zero biases, Adam lr 0.001, betas (0.9, 0.999), eps 1e-7, reshuffle every epoch, last partial batch kept, no early stopping. A1: no validation split. Check: `validation_split=0.2`, Keras style. |
| Score for ROC-AUC | Z-score: max \|Z\| (stated by the paper). Isolation Forest: `-score_samples`. Autoencoder: reconstruction error. |
| Reconstruction error | Mean of the 9 squared errors per row. Percentile: NumPy linear interpolation. |
| Threshold comparison | Strict: anomaly if error > threshold. Isolation Forest: scikit-learn's rule. |
| Sensitivity sweep | Not replicated. |
| Row cleaning | None needed (no duplicates, no missing values). Row order kept. |
| In-sample evaluation | Kept in A1 (as written); removed in A2. |
| Which run is the paper's Table II | Not knowable. Compared with both the single run (Table II) and the 10-seed mean (Table III). |
| Hardware | Docker Desktop on WSL2, x86_64, 2 CPUs and 2 GB; PyTorch and BLAS limited to 1 thread. Record: `experiments/part_a/results/run_meta.json`. |
| Z-score standard deviation | A1: divide by n (as `StandardScaler`). Check: divide by n − 1. |

**Data check.** `feature_time_48k_2048_load_1.csv`, 394,932 bytes, 2,300 rows, 9 features (`max, min, mean, sd, rms, skewness, kurtosis, crest, form`), label column `fault`, 10 classes of 230. No missing values, no duplicate rows.

**Run A2 (corrected).** Taken literally, "the test set excludes the training rows" leaves no Normal rows to test. A2 uses a blocked 5-fold over the 230 Normal rows: 5 consecutive blocks of 46; each fold trains on 184 rows and tests on the held-out block plus all 2,070 fault rows. The scaler is fitted on each fold's training rows only.

**Success criteria (fixed before results).** Z-score and Isolation Forest: false positives and missed anomalies each within 3 rows of the paper's (9 and 23 false positives, 0 missed); Isolation Forest judged on its 10-seed mean. Autoencoder: 10-seed mean accuracy within 0.03 of 0.8843.

**Added after the first results.** A false-alarm-rate and recall table comparing A1 and A2 (their test sets have different class mixes, so accuracy and precision are not comparable); and a diagnostic of the Autoencoder spread (seeds 0 and 9 at 100 and 150 epochs, extra seeds 10 to 59), which explains the mismatch only: reported numbers still use seeds 0 to 9 and 50 epochs.

## Data and licences

- **Code:** MIT licence. **Text, report and figures:** CC BY 4.0. See [`LICENSE`](LICENSE).
- **CWRU:** `experiments/data/cwru/feature_time_48k_2048_load_1.csv` comes from the Kaggle data set `brjapon/cwru-bearing-datasets` (CC BY-SA 4.0), derived from the Case Western Reserve University Bearing Data Center. It keeps its own licence.
- **SKAB:** Katser and Kozitsin (2020), https://doi.org/10.34740/KAGGLE/DSV/1693952, GitHub `waico/SKAB` (GPL-3.0). The window files in `experiments/skab/data/` are derived from it and are distributed under GPL-3.0; see `experiments/skab/data/NOTICE.md`.
- **Rinaldi & Sary (2026)**, Machine Learning for Motor Predictive Maintenance: A Comparative Study of Isolation Forest, Autoencoder, and Z-score. Jurnal Elkolind, 13(2), 337–350. https://doi.org/10.33795/elkolind.v13i2.10152. The paper itself is not included.

## Use of AI tools

Claude (Anthropic) was used as an assistant to automate repetitive or time-consuming tasks: searching for and checking literature sources, drafting and translating the report (English to French), producing figures, and running a simulated peer review of the draft. It also helped write and debug the experiment code. The research questions, protocol, methods, and interpretation of results were decided and checked by the author.
