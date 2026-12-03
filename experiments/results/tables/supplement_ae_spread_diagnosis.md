<!-- Supplement: diagnostic of the Autoencoder's spread over seeds in run A1 (section 9, entry 7). Copied from experiments/part_a/results/ae_spread_diagnosis.txt by make_report_assets.py; do not edit here. -->

```text
1. Seeds 0-9, 50 epochs
seed  accuracy  recall  final_loss  threshold  dead_units(6/3/6)
   0  0.9013    0.9014  0.0387      0.0821     0/0/0
   1  0.8978    0.8976  0.0405      0.0875     0/0/2
   2  0.8804    0.8783  0.0384      0.0829     0/1/1
   3  0.8943    0.8937  0.0377      0.0814     0/0/0
   4  0.9039    0.9043  0.0494      0.0917     0/0/2
   5  0.8865    0.8850  0.0382      0.0764     0/0/1
   6  0.8943    0.8937  0.0377      0.0792     0/0/1
   7  0.9035    0.9039  0.0543      0.0948     0/0/2
   8  0.8909    0.8899  0.0394      0.0830     0/0/3
   9  0.7674    0.7527  0.1422      0.1933     0/0/1

2. Seeds 0 and 9, longer training
seed 0,  50 epochs: final loss 0.0387, accuracy 0.9013; loss at epochs 1/10/20/30/40/50: [0.568, 0.231, 0.056, 0.041, 0.04, 0.039]
seed 0, 100 epochs: final loss 0.0350, accuracy 0.9026
seed 0, 150 epochs: final loss 0.0290, accuracy 0.8978
seed 9,  50 epochs: final loss 0.1422, accuracy 0.7674; loss at epochs 1/10/20/30/40/50: [0.945, 0.568, 0.456, 0.348, 0.237, 0.142]
seed 9, 100 epochs: final loss 0.0435, accuracy 0.9122
seed 9, 150 epochs: final loss 0.0399, accuracy 0.9126

3. Extra seeds 10-59 (diagnostic only), 50 epochs
accuracy: mean 0.8710, sd 0.0505, min 0.6265, max 0.9404
slow runs (final loss > 0.1): 4 of 50; their accuracy: [0.8243, 0.7378, 0.6265, 0.7648]
not slow: accuracy mean 0.8826, sd 0.0249
  seeds 10-19: mean 0.8753, sd 0.0283
  seeds 20-29: mean 0.8848, sd 0.0371
  seeds 30-39: mean 0.8731, sd 0.0277
  seeds 40-49: mean 0.8693, sd 0.0478
  seeds 50-59: mean 0.8527, sd 0.0898
```
