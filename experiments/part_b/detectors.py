"""Part B, step 3: shared code for the three detectors (protocol section 4.3).

Data split, scaling, the three detectors and the metrics. Used by tune.py
(validation part only) and evaluate_test.py (test part, chosen settings only).
Decisions: protocol section 9, entry 15.
"""

import platform
import random
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

FEATURES = ["mean", "sd", "rms", "skewness", "kurtosis", "crest", "form", "max", "min"]
SENSORS = ["temperature", "vibration"]
KINDS = ["spike", "strong_drift", "subtle_drift"]
SEEDS = [0, 1, 2]          # simulator seed = model seed (entry 15)
LENGTHS = [10, 20, 40]
TRAIN_END, VAL_END = 0.6, 0.8

# Grids fixed on 2026-11-14 (protocol section 4.3)
Z_RULES = ["max", "mean", "count"]
Z_THRESHOLDS = [2.0, 2.5, 3.0]
IF_TREES = [50, 100, 200]
IF_CONTAMINATIONS = [0.01, 0.05, 0.1]
AE_BOTTLENECKS = [2, 3, 4]
AE_PERCENTILES = [90, 95, 99]

# Article 1 defaults
DEFAULTS = {
    "Z-score": {"structural": "max", "cutoff": 3.0},
    "Isolation Forest": {"structural": 100, "cutoff": 0.1},
    "Autoencoder": {"structural": 3, "cutoff": 90},
}

# Autoencoder training, as in Part A (Keras defaults mimicked)
AE_EPOCHS, AE_BATCH, AE_LR, AE_EPS = 50, 32, 1e-3, 1e-7


# ---------------------------------------------------------------- data

def load_windows(data_dir, seed, length):
    w = pd.read_parquet(Path(data_dir) / f"windows-seed-{seed}-L{length}.parquet")
    t0, t1 = w["start_ts"].min(), w["end_ts"].max()
    frac = (w["start_ts"] - t0) / (t1 - t0)
    w["part"] = np.where(frac < TRAIN_END, "train", np.where(frac < VAL_END, "val", "test"))
    return w


def prepare(w, sensor, eval_part):
    """Scaled training rows (normal windows only) and scaled evaluation rows."""
    s = w[w["sensor_type"] == sensor]
    train = s[(s["part"] == "train") & ~s["is_anomalous"]]
    ev = s[s["part"] == eval_part]
    scaler = StandardScaler().fit(train[FEATURES].to_numpy(float))
    Xtr = scaler.transform(train[FEATURES].to_numpy(float))
    Xev = scaler.transform(ev[FEATURES].to_numpy(float))
    return Xtr, Xev, ev.reset_index(drop=True)


# ---------------------------------------------------------------- detectors
# Each returns anomaly scores (higher = more anomalous) and a flag function.

def zscore(Xtr, Xev, rule, threshold):
    """Data are already standardised on the training part, so |X| is |Z|."""
    z = np.abs(Xev)
    if rule == "max":
        return z.max(axis=1), z.max(axis=1) > threshold
    if rule == "mean":
        return z.mean(axis=1), z.mean(axis=1) > threshold
    if rule == "count":  # flagged if at least one feature is above threshold
        count = (z > threshold).sum(axis=1).astype(float)
        return count, count >= 1
    raise ValueError(rule)


def iforest_fit(Xtr, trees, contamination, seed):
    return IsolationForest(n_estimators=trees, contamination=contamination,
                           random_state=seed).fit(Xtr)


def iforest_score(model, Xev):
    return -model.score_samples(Xev), model.predict(Xev) == -1


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build_ae(bottleneck):
    layers = [torch.nn.Linear(9, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, bottleneck), torch.nn.ReLU(),
              torch.nn.Linear(bottleneck, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, 9)]
    for layer in layers:
        if isinstance(layer, torch.nn.Linear):
            torch.nn.init.xavier_uniform_(layer.weight)
            torch.nn.init.zeros_(layer.bias)
    return torch.nn.Sequential(*layers)


def recon_error(model, X):
    with torch.no_grad():
        Xt = torch.as_tensor(X, dtype=torch.float32)
        return ((model(Xt) - Xt) ** 2).mean(dim=1).numpy().astype(np.float64)


def ae_fit(Xtr, bottleneck, seed):
    """Returns the model and its reconstruction errors on the training rows."""
    set_seed(seed)
    model = build_ae(bottleneck)
    opt = torch.optim.Adam(model.parameters(), lr=AE_LR, betas=(0.9, 0.999), eps=AE_EPS)
    loss_fn = torch.nn.MSELoss()
    X = torch.as_tensor(Xtr, dtype=torch.float32)
    gen = torch.Generator().manual_seed(seed)
    for _ in range(AE_EPOCHS):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for start in range(0, len(X), AE_BATCH):
            batch = X[perm[start:start + AE_BATCH]]
            opt.zero_grad()
            loss_fn(model(batch), batch).backward()
            opt.step()
    model.eval()
    return model, recon_error(model, Xtr)


def grid(method):
    """(structural setting, cut-offs) pairs. For the Z-score count rule the
    threshold is part of the score, so each threshold is its own structural
    setting with a single cut-off (entry 15)."""
    if method == "Z-score":
        return ([("max", Z_THRESHOLDS), ("mean", Z_THRESHOLDS)]
                + [(f"count-{t}", [t]) for t in Z_THRESHOLDS])
    if method == "Isolation Forest":
        return [(t, IF_CONTAMINATIONS) for t in IF_TREES]
    if method == "Autoencoder":
        return [(b, AE_PERCENTILES) for b in AE_BOTTLENECKS]
    raise ValueError(method)


def default_structural(method):
    return DEFAULTS[method]["structural"]


def run_method(method, structural, cutoffs, Xtr, Xev, seed):
    """Scores on Xev and {cut-off: flags}. Scores do not depend on the cut-off,
    except for the Z-score count rule, which has one cut-off only."""
    if method == "Z-score":
        if str(structural).startswith("count-"):
            t = float(structural.split("-")[1])
            score, flag = zscore(Xtr, Xev, "count", t)
            return score, {t: flag}
        flags = {t: zscore(Xtr, Xev, structural, t)[1] for t in cutoffs}
        return zscore(Xtr, Xev, structural, cutoffs[0])[0], flags
    if method == "Isolation Forest":
        score, flags = None, {}
        for c in cutoffs:  # contamination only moves sklearn's offset
            s, f = iforest_score(iforest_fit(Xtr, int(structural), c, seed), Xev)
            if score is not None and not np.array_equal(s, score):
                raise RuntimeError("Isolation Forest score changed with contamination")
            score, flags[c] = s, f
        return score, flags
    if method == "Autoencoder":
        model, train_err = ae_fit(Xtr, int(structural), seed)
        score = recon_error(model, Xev)
        return score, {p: score > np.percentile(train_err, p) for p in cutoffs}
    raise ValueError(method)


METHODS = ["Z-score", "Isolation Forest", "Autoencoder"]


# ---------------------------------------------------------------- metrics

def ranking_metrics(y, score):
    """ROC-AUC, AUC-PR and AUC-PR above chance for one sensor."""
    share = float(np.mean(y))
    ap = average_precision_score(y, score)
    return {"roc_auc": roc_auc_score(y, score), "auc_pr": ap,
            "auc_pr_above_chance": (ap - share) / (1 - share), "share": share}


def flag_metrics(y, flag):
    tp = int(np.sum(flag & y)); fp = int(np.sum(flag & ~y)); fn = int(np.sum(~flag & y))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"TP": tp, "FP": fp, "FN": fn, "precision": precision, "recall": recall, "f1": f1}


def environment():
    return {"python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "scikit-learn": sklearn.__version__,
            "torch": torch.__version__, "torch_threads": torch.get_num_threads(),
            "platform": platform.platform(), "machine": platform.machine()}


def setup_torch():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
