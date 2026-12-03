<!-- Report table 4: integration into the prototype (RQ3). Copied from experiments/part_b/results/integration_table.md by make_report_assets.py; do not edit here. -->

# Integration of each method into the prototype (RQ3)

Discussed, not measured as an experiment (protocol section 4.5 and section 9, entry 16). Sources:
- (M) checked on 2026-11-15 with `integration_facts.py`: `dependency_sizes.json` (image `ida-part-b:2`, Python 3.11.18) and `spark_image_check.json` (image `factorypulse/spark:3.5`);
- (R05) checked on 2026-11-14 against the Apache Spark v3.5.4 source and documentation (https://github.com/apache/spark/tree/v3.5.4), PyPI package metadata and Maven Central;
- (FP) FactoryPulse v1.0.2, `spark/anomaly_detection.py`.

| | Z-score | Isolation Forest | Autoencoder |
|---|---|---|---|
| Libraries our code loads (M) | numpy, scikit-learn (StandardScaler only) | numpy, scikit-learn | numpy, scikit-learn, torch 2.5.1+cpu |
| Installed size with dependencies (M) | 270.8 MiB (numpy alone: 66.4 MiB) | 270.8 MiB | 1,038.4 MiB (torch alone: 668.0 MiB) |
| In Spark MLlib 3.5.4 (R05) | Not needed: mean, standard deviation and a comparison are plain Spark SQL | No | No (its only neural network is a classifier) |
| Already in the prototype (FP) | Yes, a different variant: hourly averages against the previous 24 hours, Spark window functions plus a Python UDF using only the standard library | No | No |
| What the Spark image (Python 3.8.10) would need (M, R05) | Nothing | scikit-learn 1.3.2, the last release for Python 3.8 (11.1 MB wheel, numpy below 2), in a pandas UDF; or LinkedIn's Spark JAR (224 KB, built for Spark 3.5.5, no Python API) | torch 2.4.1+cpu, the last release for Python 3.8 (195 MB wheel); torch 2.5.1 has no Python 3.8 build. Or train outside Spark and score with onnxruntime 1.19.2 |
| Saved model, both sensors (cost table) | 1.6 KiB: 9 means and 9 standard deviations per sensor | about 1.3 MiB: 50 trees per sensor | 8.5 KiB: weights and cut-off per sensor |

**Why the detectors run outside Spark.** The Spark image runs Python 3.8.10 and has none of numpy, pandas, pyarrow, scikit-learn or torch (M). The versions the experiment uses need a newer Python: numpy 2.1.3 and scipy 1.14.1 require Python 3.10 or later, scikit-learn 1.5.2 requires 3.9 or later (M), and torch 2.5.1 has no Python 3.8 build (R05). Putting the methods inside Spark would mean older library versions than the ones measured, and for the Autoencoder about 200 MB more in the Spark image. So the experiment code reads the Delta table directly with `deltalake` and runs as a batch job in its own container. It does not run on the stream (protocol section 5).

**Reading of the table.** Z-score is the easiest to integrate: it needs no library, and the prototype already runs a version of it inside Spark. Isolation Forest needs either an older scikit-learn inside Spark or a JVM library with no Python interface. The Autoencoder is the heaviest: the largest dependency by far, and inside Spark only with an end-of-life torch release or a second image for training.
