<!-- Supplement: share of anomalous windows per kind and window length. Copied from experiments/part_b/results/window_shares.md by make_report_assets.py; do not edit here. -->

# Share of anomalous windows per kind

Temperature and vibration windows together, non-overlapping, read from the Delta table of each pipeline run.
Shares are of all windows. A window's kind is the kind of its injected events; "mixed" holds events of two kinds.

| Seed | Length | Windows | Anomalous | Spike | Strong drift | Subtle drift | Mixed |
|---|---|---|---|---|---|---|---|
| 0 | 10 | 20,010 | 5.6% (1128) | 0.5% (99) | 1.9% (379) | 3.2% (649) | 1 |
| 0 | 20 | 10,000 | 7.2% (721) | 1.0% (98) | 2.4% (237) | 3.8% (381) | 5 |
| 0 | 40 | 4,993 | 9.9% (493) | 2.0% (98) | 3.2% (158) | 4.6% (232) | 5 |
| 1 | 10 | 19,926 | 5.8% (1146) | 0.4% (86) | 2.0% (395) | 3.3% (663) | 2 |
| 1 | 20 | 9,962 | 7.2% (716) | 0.8% (84) | 2.5% (245) | 3.8% (382) | 5 |
| 1 | 40 | 4,979 | 10.0% (496) | 1.6% (81) | 3.5% (172) | 4.7% (236) | 7 |
| 2 | 10 | 19,893 | 5.3% (1059) | 0.6% (111) | 2.1% (423) | 2.6% (524) | 1 |
| 2 | 20 | 9,944 | 6.8% (676) | 1.1% (109) | 2.7% (264) | 3.0% (299) | 4 |
| 2 | 40 | 4,966 | 9.6% (479) | 2.1% (106) | 3.5% (175) | 3.8% (190) | 8 |

Per sensor: `window_shares.csv`.
