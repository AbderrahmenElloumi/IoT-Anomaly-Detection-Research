"""Diagnostic for the Autoencoder spread mismatch in run A1.

Our 10-seed sd of accuracy is 0.0410; Article 1 reports 0.0074. Seed 9 alone
gives 0.7674. This script checks why. It does not change any reported A1 or A2
number: seeds 0-9 stay the headline result.

Checks, all on A1 main settings (scaler fitted on all 2,300 rows):
1. Per seed 0-9: final training loss, threshold, dead ReLU units (zero output
   on all 2,300 rows) per hidden layer.
2. Seeds 0 and 9 trained for 50, 100 and 150 epochs: loss curve and accuracy.
3. Extra seeds 10-59 (diagnostic only): how often a run is slow, and the spread
   of accuracy over groups of 10 seeds.

Usage: python diagnose_ae_spread.py --data <csv>   (prints a plain-text report)
"""

import argparse

import numpy as np
import torch

import replicate as r

SLOW_LOSS = 0.1  # final training loss above this = run not converged at 50 epochs


def train(Xtr, Xs, y, seed, epochs):
    r.AE_EPOCHS = epochs
    built = {}
    original = r.build_ae

    def capture():
        built["model"] = original()
        return built["model"]

    r.build_ae = capture
    try:
        pred, score, hist = r.autoencoder(Xtr, Xs, seed)
    finally:
        r.build_ae = original
        r.AE_EPOCHS = 50
    return built["model"], r.metrics(y, pred, score), hist


def dead_units(model, Xs):
    with torch.no_grad():
        h = torch.as_tensor(Xs, dtype=torch.float32)
        dead = []
        for layer in model:
            h = layer(h)
            if isinstance(layer, torch.nn.ReLU):
                dead.append(int((h.max(dim=0).values == 0).sum()))
    return dead


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    args = ap.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)

    X, y, normal_idx, _ = r.load(args.data)
    Xs = r.scale(X, np.arange(len(X)))
    Xtr = Xs[normal_idx]

    print("1. Seeds 0-9, 50 epochs")
    print("seed  accuracy  recall  final_loss  threshold  dead_units(6/3/6)")
    for seed in r.SEEDS:
        model, m, hist = train(Xtr, Xs, y, seed, 50)
        thr = np.percentile(r.recon_error(model, Xtr), r.AE_PERCENTILE)
        d = dead_units(model, Xs)
        print(f"{seed:>4}  {m['accuracy']:.4f}    {m['recall']:.4f}  {hist[-1]['loss']:.4f}"
              f"      {thr:.4f}     {d[0]}/{d[1]}/{d[2]}")

    print("\n2. Seeds 0 and 9, longer training")
    for seed in (0, 9):
        for epochs in (50, 100, 150):
            _, m, hist = train(Xtr, Xs, y, seed, epochs)
            line = f"seed {seed}, {epochs:>3} epochs: final loss {hist[-1]['loss']:.4f}, accuracy {m['accuracy']:.4f}"
            if epochs == 50:
                curve = [round(hist[i]["loss"], 3) for i in (0, 9, 19, 29, 39, 49)]
                line += f"; loss at epochs 1/10/20/30/40/50: {curve}"
            print(line)

    print("\n3. Extra seeds 10-59 (diagnostic only), 50 epochs")
    losses, accs = [], []
    for seed in range(10, 60):
        _, m, hist = train(Xtr, Xs, y, seed, 50)
        losses.append(hist[-1]["loss"])
        accs.append(m["accuracy"])
    losses, accs = np.array(losses), np.array(accs)
    slow = losses > SLOW_LOSS
    print(f"accuracy: mean {accs.mean():.4f}, sd {accs.std(ddof=1):.4f}, "
          f"min {accs.min():.4f}, max {accs.max():.4f}")
    print(f"slow runs (final loss > {SLOW_LOSS}): {slow.sum()} of 50; "
          f"their accuracy: {np.round(accs[slow], 4).tolist()}")
    print(f"not slow: accuracy mean {accs[~slow].mean():.4f}, sd {accs[~slow].std(ddof=1):.4f}")
    for start in range(0, 50, 10):
        group = accs[start:start + 10]
        print(f"  seeds {start + 10}-{start + 19}: mean {group.mean():.4f}, sd {group.std(ddof=1):.4f}")


if __name__ == "__main__":
    main()
