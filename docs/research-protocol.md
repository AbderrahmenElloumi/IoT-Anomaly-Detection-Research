# Research protocol

Locked on 2026-11-14.

This protocol was fixed before any result was produced. Changes after this date are recorded in the last section with their reason.

This is the public copy. Section 8 (the course schedule) and the change-log entries about producing the report, the slides and the repository are omitted; section and entry numbers are kept, so references from the code still resolve.

## 1. Aim and research questions

**Aim.** Find which anomaly-detection method is "la plus adaptée, selon le type d'anomalie et sous contraintes de ressources" for a streaming lakehouse prototype in industrial predictive maintenance.

**Methods.** Exactly three: Z-score, Isolation Forest, Autoencoder.

**Main question.** How do Z-score, Isolation Forest and an Autoencoder compare in detection quality and computational cost for unsupervised anomaly detection on windows of temperature and vibration readings produced by a resource-constrained streaming lakehouse prototype?

- **RQ1, detection quality (measured).** How well does each method detect anomalies, overall and per anomaly kind (global versus subtle)?
- **RQ2, computational cost (measured).** What does each method cost in training time, inference time, memory and model size on the same laptop?
- **RQ3, integration cost (discussed, not measured).** How hard is each method to fit into the prototype's stack?

**Paradigm.** Design science: an artifact (the prototype plus the experiment code) is built and evaluated with numbers. The contribution is a trade-off table, not a single winner.

## 2. Related work and gap

- Read in full: Article 1 (Rinaldi & Sary 2026), Article 2 (Basbous et al. 2026), Article 3 (Sami & Abid 2025), and Nicolae & Korodi 2026.
- Cited from a verified abstract and the relevant section only: Qiu et al. 2025 (TAB), Mejri et al. 2024, Liu & Paparrizos 2024 (TSB-AD), Cao et al. 2024, Liu, Ting & Zhou 2008.

**Gap statement.** "Prior comparisons of these three methods report detection quality and batch inference time. None found reports results per anomaly type together with memory, model size and repeated runs, on data produced by a streaming lakehouse prototype."

The report says that the search could not reach every database, so "none found" is not "none exists".

## 3. Part A: replication of Article 1

- **Data.** Kaggle `brjapon/cwru-bearing-datasets`, file `feature_time_48k_2048_load_1.csv` (CC BY-SA 4.0). First check: 2,300 rows, 9 features, 10 classes of 230.
- **Run A1, as written.** Article 1's protocol exactly, including its weakness: StandardScaler; train on the 230 Normal rows; evaluate on all 2,300 rows. Z-score with any |Z| > 3. Isolation Forest with 100 trees and contamination 0.1. Autoencoder 9-6-3-6-9, ReLU, Adam, MSE, 50 epochs, batch 32, threshold at the 90th percentile of training error. The choices Article 1 leaves unspecified, and how each was fixed, are listed in the README (section "Part A choices").
- **Success criteria.**
  - Z-score and Isolation Forest: confusion matrix within a few samples of the article's (9 and 23 false positives, 0 missed).
  - Autoencoder: 10 seeds; mean accuracy within about 0.03 of the article's own 10-seed mean, 0.8843.
  - A mismatch is reported with its likely cause. It is a result, not a failure.
- **Run A2, corrected.** Same models, but the test set excludes the training rows. Shows how much the article's numbers depend on scoring its own training data.
- Not replicated: the Autoencoder sensitivity sweep.
- Article 1's original notebook is not used.

## 4. Part B: own experiment

### 4.1 Data

- **Simulated.** The FactoryPulse simulator, changed in a fork:
  - a sidecar labels file giving, per injected event, its `event_id`, its kind and a run id;
  - a new anomaly kind, subtle drift: a slow shift that stays inside the nominal range;
  - a lower anomaly share, so that about 5 to 10 percent of windows are anomalous.
- **Anomaly kinds.** Spike (one out-of-range value; global). Strong drift (the existing drift toward the physical maximum; global). Subtle drift (new; subtle).
- **Path.** Simulator, Kafka, Spark Structured Streaming, Delta table, run once per seed. The experiment code reads the Delta table with `deltalake` on host Python. Fallback if a pipeline run fails: read the simulator output directly, and the report says so.
- **Volume.** Enough events to give at least about 5,000 windows per seed.
- **Real.** CWRU, through Part A. SKAB is an extension, added only if the planned work finishes early (see entry 17).

### 4.2 Unit of analysis

- Consecutive readings of one machine and one sensor (temperature, vibration) are cut into windows.
- Each window is described by the nine statistics Article 1 uses: mean, standard deviation, RMS, skewness, kurtosis, crest factor, form factor, maximum, minimum.
- Each sensor is scored separately. The same nine features go to all three methods.
- A window is anomalous if it contains at least one injected event. Its kind is the kind of that event.

### 4.3 Detection quality (RQ1)

- **Split by time.** First 60 percent: training, normal windows only. Next 20 percent: validation. Last 20 percent: test. No window is in two parts.
- **Scaling.** StandardScaler fitted on the training part only.
- **Tuning, equal for the three methods.** Chosen on the validation part by AUC-PR, never on the test part.
  - Cut-off setting, 3 values each: Z-score threshold 2, 2.5, 3; Isolation Forest contamination 0.01, 0.05, 0.1; Autoencoder error percentile 90, 95, 99.
  - One structural setting, 3 values each (fixed on 2026-11-14): Isolation Forest number of trees 50, 100, 200; Autoencoder bottleneck 2, 3, 4; Z-score score rule (maximum |Z|, mean |Z|, count of features above threshold).
  - Window length 10, 20, 40, shared by all three methods.
  - If tuning cannot be completed, the structural settings fall back to Article 1's values and the report says so.
- **Reported.** ROC-AUC and AUC-PR (no cut-off needed); precision, recall and F1 at Article 1's default settings and at the chosen settings; recall per anomaly kind.
- **Repetition.** 3 seeds (simulator seed and model seed). Mean and standard deviation.

### 4.4 Computational cost (RQ2)

- Measured in the experiment code on the same laptop, per method: training time; inference time per 1,000 windows (median of 10 repeats after a warm-up); peak process memory with `psutil`; model size on disk.
- Hardware and library versions are stated in the report.
- Claim allowed: relative ranking on one laptop. Not allowed: absolute production latency.

### 4.5 Integration (RQ3)

Half a page with one table: dependencies and their size per method, the limits imposed by Python 3.8 in the Spark image, and why the detectors run outside Spark. Facts are checked against the Apache Spark v3.5.4 source and documentation (https://github.com/apache/spark/tree/v3.5.4), PyPI package metadata and Maven Central.

## 5. What the report may and may not claim

- May claim: relative ranking of the three methods under the stated conditions; the direction of the trade-offs; a reproducible, seeded method.
- May not claim: that detection ran on the stream (it runs as batch on tables the streaming pipeline produced); production latency; that one method is best for industry; robustness to real sensor noise.

**Threats to validity to discuss.** The same person wrote the simulator and its anomalies. Simulated subtle drift is one form of subtlety. CWRU has no anomaly kinds and is not a time series. Timing on one laptop. Small tuning grids. Sami & Abid and Basbous et al. are not established as peer-reviewed.

## 6. Code location

- Simulator changes: a fork of `AbderrahmenElloumi/FactoryPulse`. The FactoryPulse specification is not amended.
- Replication and experiment code: this repository, under `experiments/`.

## 7. Report

- English first; French translated from it. Word and PDF. About 8 to 10 pages.
- Sections: Introduction; Related work; Research questions; Method; Article 1 replication; Experiment results; Discussion and limitations; Conclusion.
- Three tables carry the report: replication versus Article 1; detection quality by anomaly kind; cost per method.
- Article numbering in the report: Article 1 = Rinaldi & Sary, Article 2 = Basbous et al., Article 3 = Sami & Abid.

## 8. Calendar

Omitted from the public copy (course schedule).

## 9. Changes after locking

Entries 1 to 12 were decided on 2026-11-14, before any result; later entries give their own date. Part A details: README, section "Part A choices".

1. **Section 3, run A2 design (clarification).** Taken literally, "the test set excludes the training rows" leaves no Normal rows to test, because all 230 train the models. A2 uses a blocked 5-fold over the 230 Normal rows (5 consecutive blocks of 46; train on 184, test on the held-out 46 plus all 2,070 fault rows). The scaler is fitted on the training rows only. Reason: every Normal row is tested once by a model that never saw it; consecutive blocks avoid near-identical neighbour rows on both sides.
2. **Section 3, success criterion (clarification).** "Within a few samples" means at most 3 rows of difference in false positives and in missed anomalies. Isolation Forest is judged on its 10-seed mean. Fixed before any result.
3. **Section 3, additions.** Isolation Forest also runs with seeds 0 to 9. Three sensitivity checks are reported next to run A1: scaler fitted on the 230 Normal rows; Z-score standard deviation divided by n-1; Autoencoder with `validation_split=0.2`. Reason: these are unspecified choices of Article 1 that can change the numbers.
4. **Section 3, Autoencoder framework.** PyTorch, with Keras default settings mimicked. Reason: the author's choice; Keras defaults are the most likely original.
5. **Sections 4.1 and 6, simulator code location.** Simulator changes go on a branch of FactoryPulse, not on a fork. Reason: the author's choice. The FactoryPulse specification is still not amended. In this repository the changes are published as a patch against FactoryPulse v1.0.2 (`factorypulse/v1.0.2-research.patch`).
6. **Section 3, extra table (added after the first results).** A false-alarm-rate and recall table compares A1 and A2. Reason: their test sets have different class mixes, so accuracy and precision are not comparable between them. No run was changed.
7. **Section 3, mismatch diagnostic (added after the first results).** To find the likely cause of the Autoencoder's larger spread, a diagnostic trains seeds 0 and 9 for 100 and 150 epochs and runs extra seeds 10 to 59. Reason: section 3 requires a likely cause for each mismatch. The reported numbers still use seeds 0 to 9 and 50 epochs; the extra runs are reported only as explanation.
8. *Omitted from the public copy (report production).*
9. **Section 4.1, labels file (clarification and addition).** JSON Lines, one line per injected event, with six fields: `run_id`, `event_id`, `anomaly_kind` (`spike`, `strong_drift` or `subtle_drift`), `anomaly_id`, `position`, `length`. `run_id` names the simulator run (seed, event count and a short hash of every setting). `anomaly_id` numbers each injected anomaly from 0 in stream order; `position` and `length` give the event's place in it. The simulator writes the file with `--labels-out PATH`; the producer writes it to MinIO. Reason: the extra fields allow scoring per anomaly as well as per event, which matters because the first readings of a drift look normal. Details: `src/factorypulse/simulator.py` in FactoryPulse v1.0.2 with `factorypulse/v1.0.2-research.patch` applied.
10. **Section 4.1, labels location (found during implementation).** In MinIO the labels file is `labels/labels-seed-{seed}-n{n}.jsonl`, not under `backfill/` next to the events snapshot. Reason: the batch ingest job reads every `backfill/*.jsonl` file as events. No effect on results.
11. **Section 4.1, subtle drift shape (clarification).** On one machine and one sensor, for 40 to 80 consecutive readings, each reading is a healthy reading (same daily curve, same noise) plus an offset that grows linearly from 0 to 2 noise standard deviations (temperature +5.0 °C, vibration +0.5 g; unit corrected in entry 23), then is capped to the nominal range. Its events get `status = critical`, like the other kinds. Reason: keeping the noise avoids a window standard deviation near zero, which would make the drift easy to spot; 1 standard deviation was judged too hard to detect at all. Limitation: near the daily temperature peak some shifted readings sit exactly at the cap (80.0).
12. **Section 4.1, anomaly share and volume (clarification).** `anomaly_rate = 0.0015` (the chance that an anomaly starts at a free event), equal thirds of spike, strong drift and subtle drift, and 400,000 events per seed. The share of anomalous windows grows with window length, so no single setting gives 5 to 10 percent at all three lengths. Measured on seeds 0, 1 and 2 before any detector was run, with non-overlapping windows of temperature and vibration: 5.3 to 5.8 percent at length 10, 6.8 to 7.2 percent at length 20, 9.6 to 10.0 percent at length 40, and about 5,000 windows at length 40. Defaults of the simulator are unchanged.
13. **Section 4.2, windows with two anomaly kinds (clarification, decided on 2026-11-15, before any detector was run).** A window can hold injected events of two kinds; on the three seeds this happens in 1 to 8 windows per seed and window length, most often a spike or strong drift together with a subtle drift. Such a window is marked "mixed". It counts as anomalous in every overall metric (ROC-AUC, AUC-PR, precision, recall, F1). It is left out of recall per anomaly kind, and the number of mixed windows is given with the per-kind table. Reason: a mixed window is flagged mostly because of its global anomaly; counting it as a subtle-drift window would raise subtle-drift recall without the subtle drift being detected, which biases the global-versus-subtle comparison of RQ1.
14. **Sections 4.1 and 4.4, where the experiment Python runs (change, decided on 2026-11-15).** "Host Python" is read as Python outside Spark: the experiment code reads the Delta table with `deltalake` directly, but runs in a Docker image with pinned versions (`python:3.11-slim`, `experiments/part_b/requirements.txt`), as Part A did, not in the laptop's own Python. Hardware is recorded as in Part A: Python's `platform` fields from inside the container and the container's CPU and memory limits. Reason: pinned versions make the runs repeatable, and the container limits keep the laptop's load low. The cost measurements of section 4.4 are therefore taken inside a container with stated limits; the relative ranking claim is unchanged.
15. **Section 4.3, how tuning chooses (clarification, decided on 2026-11-15, before any detector was run).**
    - *Cut-off settings.* AUC-PR depends only on how windows are ranked by score, and a cut-off setting (Z-score threshold for the maximum and mean rules, Isolation Forest contamination, Autoencoder percentile) does not change that ranking, so AUC-PR cannot choose it. Tuning has two steps. Step 1 chooses the window length and the structural setting by AUC-PR. Step 2 then chooses the cut-off by F1 on the validation part. For the Z-score count rule the threshold is part of the score, so the threshold is chosen together with the rule in step 1, and step 2 has nothing left to choose.
    - *Window length.* One length for all three methods, so that they are tested on the same windows. The chance level of AUC-PR equals the share of anomalous windows, which grows with length (about 5.6 percent at 10, 9.9 percent at 40), so raw AUC-PR favours long windows. Step 1 therefore uses AUC-PR above chance, (AUC-PR − share) / (1 − share). The length is the one with the highest value averaged over the three methods, each method at its best structural setting for that length.
    - *Sensors.* Each method trains one model per sensor. One setting per method serves both sensors and is chosen on the mean over sensors. ROC-AUC and AUC-PR are computed per sensor and then averaged, because scores from two models are not on one scale. Precision, recall, F1 and recall per kind are computed on both sensors pooled, because a flag means the same for both.
    - *Seeds.* Model seed equals simulator seed: pairs (0, 0), (1, 1), (2, 2). Each tuning step uses the mean over the three seeds' validation parts, giving one chosen setting per method. Models are trained on the training part only and are not retrained before the test run. Standard deviation over seeds divides by n − 1.
    - *Split.* One time cut for all streams, by window start time. The data covers one simulated day, so training is the first 60 percent of the day, validation the next 20 percent, test the last 20 percent. Anomalous windows are removed from the training part only.
    - *Article 1's default settings* (Z-score maximum rule and threshold 3, Isolation Forest 100 trees and contamination 0.1, Autoencoder bottleneck 3 and percentile 90) are evaluated at the chosen window length.
    Reason: the protocol's tuning rule could not choose the cut-off settings, and raw AUC-PR would bias the choice of window length.
16. **Sections 4.4, 4.5 and 7, how cost is measured and what the report gets (clarification and one change, decided on 2026-11-15, before any cost measurement).**
    - *Settings.* Cost is measured at the chosen settings and window length 40 only, not at Article 1's default settings. Of the settings that differ, only the Isolation Forest tree count (100 versus 50) changes cost much; the report says so without a measured number.
    - *What a method includes.* The StandardScaler is part of every method. Training time covers fitting the scaler and the model, and for the Autoencoder the training errors that set its cut-off. Inference covers scaling, scoring and flagging.
    - *Unit.* Each method has one model per sensor. Training time and model size per seed are the sums over the two sensor models. Inference time is per model, then averaged over the two sensors. Every value is given as mean and standard deviation over the 3 seeds.
    - *Inference batch.* The test windows of one sensor (about 490) are repeated in order until there are exactly 1,000. The test part is used for timing only; no setting is chosen from it.
    - *Isolation Forest scoring once.* `detectors.py` computes the Isolation Forest scores twice (once for the score and again inside `predict`). The cost code computes them once and derives the flag from the model's own offset. Its scores and flags are checked to be identical to those of `detectors.py`. The quality code and results are not changed.
    - *Memory (change).* `psutil` cannot report peak memory on Linux, where the containers run. Peak memory is read instead from the kernel's own peak counter (`VmHWM` in `/proc/self/status`). Each method and seed runs in a fresh process that loads only the libraries that method needs. Two values are reported: the total peak, libraries included, and the peak above the level reached after loading the libraries and data (the counter is reset at that point through `/proc/self/clear_refs`).
    - *Model size.* Bytes on disk. Z-score: the scaler. Isolation Forest: the scaler and the model, saved with `joblib` without compression. Autoencoder: the scaler with `joblib`, and the weights and the cut-off with `torch.save`.
    - *Hardware.* Same image (`ida-part-b:2`) and limits (2 CPUs, 2 GB, 1 thread) as the quality runs. The CPU model and memory are recorded in addition to Python's `platform` fields.
    - *Integration table (section 4.5).* Dependency size has two columns: the installed size in the image the experiment ran in (measured) and what the Spark image would need under Python 3.8 (checked against PyPI package metadata). The Spark image's Python version and missing packages were checked on 2026-11-15. The FactoryPulse job `spark/anomaly_detection.py`, a Z-score on hourly averages that runs inside Spark with no extra library, is cited as evidence for Z-score, with a note that it is not the Z-score of this experiment.
    - *Report-ready files (section 7).* All final tables and figures are collected in `experiments/results/` by one script from the part folders; nothing there is edited by hand. Figures: recall per anomaly kind (default and chosen settings), and detection quality against inference time.
    Reason: section 4.4 does not say how the scaler, the two sensor models or a test part smaller than 1,000 windows are counted, and its memory tool does not give a peak on Linux; section 7 names no figures.
17. **Section 4.1, SKAB extension (addition, decided on 2026-11-15, after the planned work had finished early, and before any SKAB sensor value was looked at or any detector was run on it).** Only the file list and the `anomaly` column were read to write this plan.
    - *Data.* SKAB v0.9 from GitHub `waico/SKAB`, commit `b2c0d46c2971dcbfe71e26087b6d231998bb91c2` (licence GPL-3.0; not committed to this repository; cited as Katser and Kozitsin 2020, DOI 10.34740/KAGGLE/DSV/1693952). 35 files read with `sep=";"`: one normal-only file (9,405 rows) and 34 files with one anomaly each (about 1,100 rows, one reading per second). The column `anomaly` is the label; `changepoint` is not used. Files are read directly, not through the pipeline, and the report says so.
    - *Sensors.* `Temperature` (motor body) as temperature and `Accelerometer1RMS` as vibration, scored separately as in Part B. The other columns are not used.
    - *Windows.* As in section 4.2: non-overlapping windows of consecutive rows inside each file, starting at row 0, the last incomplete window dropped, the same nine statistics. A window is anomalous if it holds at least one row with `anomaly = 1`. Gaps in `datetime` are ignored.
    - *Split.* Training: all windows of the normal-only file, and the windows inside the first 400 rows of each anomaly file (the split of the SKAB authors' own code, `core/utils.py`, `train_size=400`), with anomalous windows removed. The remaining windows of each anomaly file go to validation or test by file: per seed, the files of each folder (valve1 16, valve2 4, other 14) are shuffled and split in halves, so validation and test each hold 17 files. 400 is a multiple of 10, 20 and 40, so no window straddles the cut.
    - *Tuning and test.* The grids, the two-step rule and the window lengths of section 4.3 and entry 15, on the validation files only; one test run per seed at the chosen and at Article 1's default settings.
    - *Seeds.* 0, 1 and 2; each seed sets the file split and the model seed.
    - *Reported.* Overall metrics only: ROC-AUC, AUC-PR, precision, recall, F1 and false-alarm rate, mean and standard deviation over seeds. Recall per folder is given as description. SKAB has no global or subtle labels, and the few files with a clear shape are too few to test, so SKAB does not answer the per-kind part of RQ1. No cost measurement on SKAB. Many more SKAB windows are anomalous than in Part B, so AUC-PR is not compared between the two datasets. The plan estimated 35 to 40 percent; measured after the windows were built and before any detector was run, 55 to 60 percent of the validation and test windows are anomalous (55.1 percent at length 10, 56.9 at 20, 59.7 at 40), against about 10 percent in Part B.
    - *Stopping rule.* If SKAB is not finished by the end of 2026-11-17, it is left out of the results and named as future work.
    Reason: the planned work had finished early, as section 4.1 requires for the extension; SKAB is the only candidate with both temperature and vibration, and it tests the methods on real data.
18. *Omitted from the public copy (report production).*
19. **Sections 2 and 7, Isolation Forest source and report-ready files (additions, decided on 2026-11-15; no result changed).**
    - *Isolation Forest source.* Liu, Ting and Zhou (2008) was read in full (author copy), not only from a verified abstract as section 2 states. The report cites it only for what it says: random splits on sub-samples, anomalies isolated by shorter paths, and good results with normal-only training on two data sets. The contamination cut-off is scikit-learn's and is attributed to scikit-learn, because the paper fixes no cut-off.
    - *Two more report-ready files.* `make_report_assets.py` also writes `supplement_ae_spread_diagnosis.md` (copy of `part_a/results/ae_spread_diagnosis.txt`) and `supplement_a2_false_alarms_per_block.md` (computed from `part_a/results/runs.csv`) to `experiments/results/tables/`. The per-block totals equal those of Table A2. A re-run left every earlier table and figure byte-identical.
    Reason: every number in the report must come from `experiments/results/`; sections 5.4 and 5.5 of the report used numbers that were only in `part_a/results/`.
20. **Section 7, report revision after an internal review (changes, decided on 2026-11-15; no result changed, no new run).** An internal review of the draft recommended a major revision; these fixes were made:
    - *Title and framing.* The title reads "...on data from a streaming lakehouse prototype", and the introduction says in its second paragraph that detection ran as batch on the Delta tables. The main question is unchanged.
    - *Main answer.* Section 7.1 answers per anomaly kind and criterion, states that the test separates the methods weakly, and names no single winner; the claim that the trade-off "points towards Z-score" was removed.
    - *Wording of the replication.* "Most likely" is kept everywhere for the scaler explanation; the A2 false-alarm rise is given with its counts.
    - *Corrections.* The Isolation Forest model size is for both sensors. The limitation that test temperature levels were not seen in training was wrong (checked on the window files: test levels lie inside the training range; only the hours differ) and was replaced.
    - *Additions.* An abstract; Appendix C with per-seed values, computed by `make_report_assets.py` from `part_b/results/test_runs.csv` into `results/tables/supplement_per_seed.md`; the flag-every-window F1 on SKAB and the scoring time per simulated day, both computed from reported numbers; limitations on the missing positive control, Autoencoder convergence, the label-based tie-break, the prototype's own hourly Z-score and CUSUM/EWMA (named, not cited); the conflicting result of Nicolae and Korodi in section 7.2.
    - *TSB-AD citation.* Liu and Paparrizos (2024) has no DOI or arXiv ID that could be located; it is cited with its NeurIPS proceedings URL, where the paper was read. This is the one exception to the rule that every citation has a resolving DOI or arXiv ID.
    - Not done: no new runs (Autoencoder loss check, ROC-AUC per kind, more seeds) and no new sources beyond section 2's list.
    Reason: the review found overstated claims and two factual slips; all fixes use existing results.
21. *Omitted from the public copy (report production).*

22. *Omitted from the public copy (report production).*

23. **Section 7, report content (changes, decided on 2026-11-17; no result changed, no new run).**
    - *Corrections.* The prototype's vibration unit is `g_pp` (its data contract), not mm/s as written in Section 4.1 and in entry 11; the report now gives vibration in g and names the unit `g_pp` (presumably g peak to peak; the prototype does not expand it). While an anomaly is active the simulator gives every event to the same stream, so an anomaly's readings follow each other back to back: a strong drift spans about 5 to 9 s and a subtle drift about 9 to 17 s of simulated time, while 40 healthy readings span about 4.6 minutes. Section 4.2 said "40 readings cover about 4.6 minutes" without that qualification. Both points come from the simulator code at commit 58ea940 (FactoryPulse v1.0.2 with the patch). Section 7.3 gains a limitation: "slow" drift means slow over readings, not over hours; the detectors count readings, so the results stand.
    - *IoT context.* Section 4.1 now describes the event message, the Kafka topic, the validation against the data contract, the Delta table on MinIO and the batch merge, and names the prototype components the study did not use (dbt, Great Expectations, Airflow, dashboard). Section 4.8 describes the SKAB test rig and its experiments, Section 5.1 the CWRU rig and its machined faults, and the Introduction cites Article 1's figure that bearings cause about 41 percent of induction-motor failures (second-hand, as Article 1 reports it). New Appendix F compares the three data sources. Only facts stated by the sources are used (Kaggle description, Article 1, SKAB documentation, FactoryPulse code); the physical causes of the simulated anomalies are not modelled and the report says so. No sources on bearing-fault physics were added.
    - *State of the art.* Six sources added, each identifier resolved on Crossref, arXiv or doi.org on 2026-11-17: Smith and Randall (2015) and Rosa et al. (2024) on the CWRU data as a test set; Wu and Keogh (2021) and Paparrizos et al. (2022, TSB-UAD) on the reliability of benchmark rankings; Lavin and Ahmad (2015, NAB) on streaming evaluation; Cook et al. (2020) on IoT anomaly detection. All were read in the abstract only, Rosa et al. also in the introduction; Section 7.3 states this and each is cited only for what those parts say.
    Reason: the report lacked context on the IoT side of the data and a state of the art around Article 1's data set.

24. *Omitted from the public copy (report production).*