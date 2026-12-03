"""Part A: replication of Article 1 (Rinaldi & Sary 2026) on CWRU.

Runs A1 (article's protocol as written, with pre-agreed sensitivity checks) and
A2 (corrected: Normal test rows never seen in training, blocked 5-fold).
Every choice the article leaves open is listed in the README, section "Part A choices".

Usage: python replicate.py --data <csv> --out <results dir>
"""

import argparse
import json
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.preprocessing import StandardScaler

FEATURES = ["max", "min", "mean", "sd", "rms", "skewness", "kurtosis", "crest", "form"]
LABEL = "fault"
NORMAL = "Normal_1"
SEEDS = list(range(10))
N_FOLDS = 5

# Article 1 settings
Z_THRESHOLD = 3.0
IF_TREES = 100
IF_CONTAMINATION = 0.1
AE_EPOCHS = 50
AE_BATCH = 32
AE_PERCENTILE = 90
AE_LR = 1e-3
AE_EPS = 1e-7  # Keras Adam default (decision: mimic Keras defaults)


# ---------------------------------------------------------------- data

def load(path):
    df = pd.read_csv(path)
    checks = {
        "rows": len(df),
        "features_present": all(f in df.columns for f in FEATURES),
        "n_classes": int(df[LABEL].nunique()),
        "class_sizes": sorted(set(df[LABEL].value_counts().tolist())),
        "missing_values": int(df[FEATURES + [LABEL]].isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
    }
    ok = (checks["rows"] == 2300 and checks["features_present"]
          and checks["n_classes"] == 10 and checks["class_sizes"] == [230])
    if not ok:
        sys.exit(f"Data check failed: {checks}")
    X = df[FEATURES].to_numpy(dtype=np.float64)
    y = (df[LABEL] != NORMAL).to_numpy(dtype=int)  # 1 = Anomaly (positive)
    normal_idx = np.flatnonzero(y == 0)  # file order kept
    return X, y, normal_idx, checks


# ---------------------------------------------------------------- metrics

def metrics(y_true, y_pred, score):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp),
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, score),
    }


# ---------------------------------------------------------------- detectors
# Each returns (pred 0/1, anomaly score: higher = more anomalous) for X_eval.

def zscore(X_train, X_eval, ddof=0):
    mu = X_train.mean(axis=0)
    sd = X_train.std(axis=0, ddof=ddof)
    z = np.abs((X_eval - mu) / sd)
    score = z.max(axis=1)
    pred = (z > Z_THRESHOLD).any(axis=1).astype(int)
    return pred, score


def iforest(X_train, X_eval, seed):
    model = IsolationForest(n_estimators=IF_TREES, contamination=IF_CONTAMINATION,
                            random_state=seed)
    model.fit(X_train)
    pred = (model.predict(X_eval) == -1).astype(int)
    score = -model.score_samples(X_eval)
    return pred, score


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build_ae():
    layers = [torch.nn.Linear(9, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, 3), torch.nn.ReLU(),
              torch.nn.Linear(3, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, 9)]
    for layer in layers:
        if isinstance(layer, torch.nn.Linear):  # Keras defaults
            torch.nn.init.xavier_uniform_(layer.weight)
            torch.nn.init.zeros_(layer.bias)
    return torch.nn.Sequential(*layers)


def recon_error(model, X):
    with torch.no_grad():
        Xt = torch.as_tensor(X, dtype=torch.float32)
        return ((model(Xt) - Xt) ** 2).mean(dim=1).numpy().astype(np.float64)


def autoencoder(X_train, X_eval, seed, validation_split=0.0):
    """Keras-style training. validation_split holds out the LAST fraction of
    training rows (as Keras does, before shuffling); those rows are only
    monitored. Threshold uses all rows passed in X_train, as a Keras user
    calling model.predict(X_train) would."""
    set_seed(seed)
    model = build_ae()
    opt = torch.optim.Adam(model.parameters(), lr=AE_LR, betas=(0.9, 0.999), eps=AE_EPS)
    loss_fn = torch.nn.MSELoss()
    n_fit = int(round(len(X_train) * (1 - validation_split)))
    Xfit = torch.as_tensor(X_train[:n_fit], dtype=torch.float32)
    Xval = torch.as_tensor(X_train[n_fit:], dtype=torch.float32)
    gen = torch.Generator().manual_seed(seed)
    history = []
    for _ in range(AE_EPOCHS):
        model.train()
        perm = torch.randperm(n_fit, generator=gen)
        total = 0.0
        for start in range(0, n_fit, AE_BATCH):
            batch = Xfit[perm[start:start + AE_BATCH]]
            opt.zero_grad()
            loss = loss_fn(model(batch), batch)
            loss.backward()
            opt.step()
            total += loss.item() * len(batch)
        model.eval()
        entry = {"loss": total / n_fit}
        if len(Xval):
            with torch.no_grad():
                entry["val_loss"] = loss_fn(model(Xval), Xval).item()
        history.append(entry)
    threshold = np.percentile(recon_error(model, X_train), AE_PERCENTILE)
    score = recon_error(model, X_eval)
    pred = (score > threshold).astype(int)
    return pred, score, history


# ---------------------------------------------------------------- runs

def scale(X, fit_rows):
    return StandardScaler().fit(X[fit_rows]).transform(X)


def run_a1(X, y, normal_idx):
    """Train on 230 Normal rows, evaluate on all 2,300 rows (in-sample Normal)."""
    rows = []
    all_rows = np.arange(len(X))
    scalings = {"all_rows": all_rows, "normal_rows": normal_idx}
    for scaler_fit, fit_rows in scalings.items():
        Xs = scale(X, fit_rows)
        Xtr = Xs[normal_idx]
        base = {"run": "A1", "scaler_fit": scaler_fit}
        for ddof in (0, 1):
            pred, score = zscore(Xtr, Xs, ddof=ddof)
            rows.append({**base, "method": "Z-score", "variant": f"ddof={ddof}",
                         "seed": None, **metrics(y, pred, score)})
        for seed in SEEDS:
            pred, score = iforest(Xtr, Xs, seed)
            rows.append({**base, "method": "Isolation Forest", "variant": "main",
                         "seed": seed, **metrics(y, pred, score)})
        for seed in SEEDS:
            pred, score, _ = autoencoder(Xtr, Xs, seed)
            rows.append({**base, "method": "Autoencoder", "variant": "main",
                         "seed": seed, **metrics(y, pred, score)})
        if scaler_fit == "all_rows":
            for seed in SEEDS:
                pred, score, _ = autoencoder(Xtr, Xs, seed, validation_split=0.2)
                rows.append({**base, "method": "Autoencoder", "variant": "val_split=0.2",
                             "seed": seed, **metrics(y, pred, score)})
    return rows


def run_a2(X, y, normal_idx):
    """Blocked 5-fold over the 230 Normal rows (file order). Fold k trains on
    the other 4 blocks (184 rows), tests on block k (46) + all 2,070 fault rows.
    Scaler fitted on the training rows only."""
    rows = []
    fault_idx = np.flatnonzero(y == 1)
    blocks = np.array_split(normal_idx, N_FOLDS)
    for k, held_out in enumerate(blocks):
        train_idx = np.setdiff1d(normal_idx, held_out)
        test_idx = np.concatenate([held_out, fault_idx])
        Xs = scale(X, train_idx)
        Xtr, Xte, yte = Xs[train_idx], Xs[test_idx], y[test_idx]
        base = {"run": "A2", "scaler_fit": "train_rows", "fold": k}
        pred, score = zscore(Xtr, Xte, ddof=0)
        rows.append({**base, "method": "Z-score", "variant": "ddof=0", "seed": None,
                     **metrics(yte, pred, score)})
        for seed in SEEDS:
            pred, score = iforest(Xtr, Xte, seed)
            rows.append({**base, "method": "Isolation Forest", "variant": "main",
                         "seed": seed, **metrics(yte, pred, score)})
            pred, score, _ = autoencoder(Xtr, Xte, seed)
            rows.append({**base, "method": "Autoencoder", "variant": "main",
                         "seed": seed, **metrics(yte, pred, score)})
    return rows


def environment():
    return {
        "python": platform.python_version(),
        "numpy": np.__version__, "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__, "torch": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "platform": platform.platform(), "machine": platform.machine(),
        "processor": platform.processor(),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)

    X, y, normal_idx, checks = load(args.data)
    t0 = time.time()
    rows = run_a1(X, y, normal_idx) + run_a2(X, y, normal_idx)
    # One loss curve for the record (A1, scaler on all rows, seed 0, val split check)
    Xs = scale(X, np.arange(len(X)))
    _, _, history = autoencoder(Xs[normal_idx], Xs, 0, validation_split=0.2)

    pd.DataFrame(rows).to_csv(out / "runs.csv", index=False)
    meta = {"data_checks": checks, "environment": environment(),
            "seeds": SEEDS, "n_folds": N_FOLDS,
            "runtime_seconds": round(time.time() - t0, 1),
            "loss_curve_A1_seed0_valsplit": history}
    (out / "run_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({k: meta[k] for k in ("data_checks", "environment", "runtime_seconds")},
                     indent=2))


if __name__ == "__main__":
    main()
