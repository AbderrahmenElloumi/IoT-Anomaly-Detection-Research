"""Part B, step 4: computational cost of the three methods (protocol 4.4).

How cost is counted: protocol section 9, entry 16. In short:
- chosen settings and window length 40 only (read from chosen_settings.json);
- the StandardScaler is part of every method;
- one model per sensor; training time and model size per seed are summed over
  the two sensors, inference time is per model and averaged over the sensors;
- inference on a batch of exactly 1,000 windows (the sensor's test windows
  repeated in order), median of 10 repeats after one warm-up;
- peak memory from the kernel counter VmHWM, in a fresh process per method and
  seed that loads only the libraries that method needs;
- model size: bytes on disk (joblib without compression, torch.save).

The parent process prepares the inputs and reference scores with detectors.py
(the code that produced the quality results), then starts one worker process
per method and seed. Each worker checks that its scores and flags on the test
part are identical to the reference, so the timed code is the evaluated code.

Usage: python cost.py --windows <dir> --results <results dir> [--host TEXT]
Outputs: cost_runs.csv (one row per model), cost_processes.csv (one row per
method and seed), cost_table.md, cost_meta.json
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SENSORS = ["temperature", "vibration"]  # same as detectors.SENSORS
BATCH = 1000
WARMUP, REPEATS = 1, 10


# ---------------------------------------------------------------- memory

def proc_status(key):
    """Value of a /proc/self/status field, in bytes."""
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith(key + ":"):
                return int(line.split()[1]) * 1024
    raise KeyError(key)


def reset_peak():
    """Reset VmHWM to the current resident size (Linux clear_refs, value 5)."""
    with open("/proc/self/clear_refs", "w") as f:
        f.write("5")


# ---------------------------------------------------------------- worker
# Only the libraries a method needs are imported, inside the functions.

def train(method, structural, cutoff, seed, Xtr_raw):
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler().fit(Xtr_raw)
    if method == "Z-score":
        if structural not in ("max", "mean"):
            raise ValueError(f"rule {structural} not supported here")
        return {"scaler": scaler, "rule": structural, "threshold": float(cutoff)}
    Xtr = scaler.transform(Xtr_raw)
    if method == "Isolation Forest":
        from sklearn.ensemble import IsolationForest
        model = IsolationForest(n_estimators=int(structural), contamination=float(cutoff),
                                random_state=seed).fit(Xtr)
        return {"scaler": scaler, "model": model}
    if method == "Autoencoder":
        model = ae_fit(Xtr, int(structural), seed)
        import numpy as np
        threshold = float(np.percentile(recon_error(model, Xtr), float(cutoff)))
        return {"scaler": scaler, "model": model, "threshold": threshold}
    raise ValueError(method)


def infer(method, m, X_raw):
    """Scores and flags; the same arithmetic as detectors.py."""
    import numpy as np
    X = m["scaler"].transform(X_raw)
    if method == "Z-score":
        z = np.abs(X)
        score = z.max(axis=1) if m["rule"] == "max" else z.mean(axis=1)
        return score, score > m["threshold"]
    if method == "Isolation Forest":
        raw = m["model"].score_samples(X)  # scored once
        return -raw, (raw - m["model"].offset_) < 0  # IsolationForest.predict's rule
    if method == "Autoencoder":
        score = recon_error(m["model"], X)
        return score, score > m["threshold"]
    raise ValueError(method)


def ae_fit(Xtr, bottleneck, seed):
    """Same as detectors.ae_fit (checked by the identical-scores test)."""
    import random
    import numpy as np
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    layers = [torch.nn.Linear(9, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, bottleneck), torch.nn.ReLU(),
              torch.nn.Linear(bottleneck, 6), torch.nn.ReLU(),
              torch.nn.Linear(6, 9)]
    for layer in layers:
        if isinstance(layer, torch.nn.Linear):
            torch.nn.init.xavier_uniform_(layer.weight)
            torch.nn.init.zeros_(layer.bias)
    model = torch.nn.Sequential(*layers)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, betas=(0.9, 0.999), eps=1e-7)
    loss_fn = torch.nn.MSELoss()
    X = torch.as_tensor(Xtr, dtype=torch.float32)
    gen = torch.Generator().manual_seed(seed)
    for _ in range(50):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for start in range(0, len(X), 32):
            batch = X[perm[start:start + 32]]
            opt.zero_grad()
            loss_fn(model(batch), batch).backward()
            opt.step()
    model.eval()
    return model


def recon_error(model, X):
    import numpy as np
    import torch
    with torch.no_grad():
        Xt = torch.as_tensor(X, dtype=torch.float32)
        return ((model(Xt) - Xt) ** 2).mean(dim=1).numpy().astype(np.float64)


def save(method, m, folder):
    """Writes the model files and returns their total size in bytes."""
    import joblib
    paths = [folder / "scaler.joblib"]
    joblib.dump(m["scaler"], paths[0], compress=0)
    if method == "Isolation Forest":
        paths.append(folder / "model.joblib")
        joblib.dump(m["model"], paths[1], compress=0)
    if method == "Autoencoder":
        import torch
        paths.append(folder / "model.pt")
        torch.save({"state_dict": m["model"].state_dict(), "threshold": m["threshold"]}, paths[1])
    return sum(p.stat().st_size for p in paths)


def worker(args):
    import numpy as np
    from sklearn.preprocessing import StandardScaler  # noqa: F401  (every method)
    if args.method == "Isolation Forest":
        from sklearn.ensemble import IsolationForest  # noqa: F401
    if args.method == "Autoencoder":
        import torch
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
    inputs = Path(args.inputs)
    data = {s: dict(np.load(inputs / f"seed{args.seed}-{s}.npz")) for s in SENSORS}
    batches = {s: data[s]["Xte"][np.arange(BATCH) % len(data[s]["Xte"])] for s in SENSORS}

    rss_after_imports = proc_status("VmRSS")
    hwm_imports = proc_status("VmHWM")
    reset_peak()
    baseline = proc_status("VmRSS")

    models, rows = {}, []
    for s in SENSORS:
        t0 = time.perf_counter()
        models[s] = train(args.method, args.structural, args.cutoff, args.seed, data[s]["Xtr"])
        train_s = time.perf_counter() - t0
        times = []
        for i in range(WARMUP + REPEATS):
            t0 = time.perf_counter()
            infer(args.method, models[s], batches[s])
            if i >= WARMUP:
                times.append(time.perf_counter() - t0)
        rows.append({"sensor": s, "train_s": train_s, "n_train": len(data[s]["Xtr"]),
                     "n_test": len(data[s]["Xte"]),
                     "infer_ms_median": 1000 * float(np.median(times)),
                     "infer_ms_min": 1000 * min(times), "infer_ms_max": 1000 * max(times)})
    peak_work = proc_status("VmHWM")

    with tempfile.TemporaryDirectory() as tmp:
        for r in rows:
            folder = Path(tmp) / r["sensor"]
            folder.mkdir()
            r["size_bytes"] = save(args.method, models[r["sensor"]], folder)
    for r in rows:  # identical to detectors.py on the test part?
        score, flag = infer(args.method, models[r["sensor"]], data[r["sensor"]]["Xte"])
        ref = data[r["sensor"]]
        key = args.method.replace(" ", "_")
        r["scores_identical"] = bool(np.array_equal(score, ref[f"score_{key}"]))
        r["flags_identical"] = bool(np.array_equal(flag, ref[f"flag_{key}"]))

    print(json.dumps({"method": args.method, "seed": args.seed, "models": rows,
                      "rss_after_imports": rss_after_imports, "hwm_imports": hwm_imports,
                      "baseline_rss": baseline, "peak_work_hwm": peak_work,
                      "modules": sorted(m for m in ("sklearn.ensemble", "torch", "pandas")
                                        if m in sys.modules)}))


# ---------------------------------------------------------------- parent

def prepare_inputs(windows_dir, chosen, inputs):
    """Raw training and test rows per seed and sensor, and reference scores and
    flags from detectors.py at the chosen settings."""
    import numpy as np
    import detectors as d
    d.setup_torch()
    length = chosen["length"]
    for seed in d.SEEDS:
        w = d.load_windows(windows_dir, seed, length)
        for sensor in SENSORS:
            s = w[w["sensor_type"] == sensor]
            train = s[(s["part"] == "train") & ~s["is_anomalous"]]
            test = s[s["part"] == "test"]
            arrays = {"Xtr": train[d.FEATURES].to_numpy(float),
                      "Xte": test[d.FEATURES].to_numpy(float)}
            Xtr, Xte, _ = d.prepare(w, sensor, "test")
            for method in d.METHODS:
                c = chosen["methods"][method]
                score, flags = d.run_method(method, c["structural"], [c["cutoff"]], Xtr, Xte, seed)
                (flag,) = flags.values()
                key = method.replace(" ", "_")
                arrays[f"score_{key}"], arrays[f"flag_{key}"] = score, flag
            np.savez(inputs / f"seed{seed}-{sensor}.npz", **arrays)
    return d


def cpu_and_memory():
    info = {}
    with open("/proc/cpuinfo") as f:
        names = {line.split(":", 1)[1].strip() for line in f if line.startswith("model name")}
    info["cpu_model"] = sorted(names)
    info["vm_mem_total_kb"] = proc_status_file("/proc/meminfo", "MemTotal")
    info["os_cpu_count"] = os.cpu_count()
    for name in ("cpu.max", "memory.max"):
        p = Path("/sys/fs/cgroup") / name
        info[f"cgroup_{name}"] = p.read_text().strip() if p.exists() else None
    return info


def proc_status_file(path, key):
    with open(path) as f:
        for line in f:
            if line.startswith(key + ":"):
                return int(line.split()[1])
    return None


def ms(series, digits):
    return f"{series.mean():.{digits}f} ± {series.std(ddof=1):.{digits}f}"


def cost_md(per_seed, chosen):
    import detectors as d
    mib = 2 ** 20
    lines = ["# Computational cost per method (RQ2)", "",
             f"Chosen settings, window length {chosen['length']}. Mean ± standard deviation "
             "(n − 1) over 3 seeds. One container: 2 CPUs, 2 GB, 1 thread. Relative ranking "
             "on one laptop only; not production latency. Protocol section 4.4 and "
             "section 9, entry 16.", "",
             "| Method | Settings | Training time, s (both sensors) | Inference, ms per 1,000 "
             "windows (one model) | Peak memory, MiB (total) | Peak memory above baseline, "
             "MiB | Model size, KiB (both sensors) |",
             "|---|---|---|---|---|---|---|"]
    for m in d.METHODS:
        g = per_seed[per_seed.method == m]
        c = chosen["methods"][m]
        lines.append(f"| {m} | {c['structural']}, {c['cutoff']} | {ms(g.train_s, 3)} | "
                     f"{ms(g.infer_ms, 3)} | {ms(g.peak_total / mib, 1)} | "
                     f"{ms(g.peak_work / mib, 1)} | {ms(g.size_bytes / 1024, 1)} |")
    lines += ["",
              "Training time: fitting the scaler and the model (for the Autoencoder also the "
              "training errors that set its cut-off), summed over the temperature and "
              "vibration models. Inference: scaling, scoring and flagging a batch of 1,000 "
              "windows (the sensor's test windows repeated in order); median of 10 repeats "
              "after one warm-up, then the mean of the two sensor models. Peak memory "
              "(total): the process's highest resident memory, libraries included; each "
              "method and seed ran in a fresh process that loaded only that method's "
              "libraries. Peak memory above baseline: the highest resident memory while "
              "training and scoring both sensor models, minus the level after loading "
              "libraries and data. Model size: scaler and model files on disk, both sensors.",
              ""]
    return "\n".join(lines)


def parent(args):
    import pandas as pd
    res = Path(args.results)
    chosen = json.loads((res / "chosen_settings.json").read_text())
    t_start = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        inputs = Path(tmp)
        d = prepare_inputs(args.windows, chosen, inputs)
        print("inputs and reference scores ready", flush=True)
        outputs = []
        for method in d.METHODS:
            c = chosen["methods"][method]
            for seed in d.SEEDS:
                cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker",
                       "--method", method, "--seed", str(seed), "--inputs", str(inputs),
                       "--structural", str(c["structural"]), "--cutoff", str(c["cutoff"])]
                out = subprocess.run(cmd, check=True, capture_output=True, text=True)
                outputs.append(json.loads(out.stdout.strip().splitlines()[-1]))
                print(f"{method} seed {seed} done", flush=True)

    model_rows, proc_rows = [], []
    for o in outputs:
        for r in o["models"]:
            model_rows.append({"method": o["method"], "seed": o["seed"], **r})
        proc_rows.append({"method": o["method"], "seed": o["seed"],
                          "rss_after_imports": o["rss_after_imports"],
                          "hwm_imports": o["hwm_imports"], "baseline_rss": o["baseline_rss"],
                          "peak_work_hwm": o["peak_work_hwm"],
                          "peak_total": max(o["hwm_imports"], o["peak_work_hwm"]),
                          "peak_work": o["peak_work_hwm"] - o["baseline_rss"],
                          "modules_loaded": " ".join(o["modules"])})
    models = pd.DataFrame(model_rows)
    procs = pd.DataFrame(proc_rows)
    bad = models[~(models.scores_identical & models.flags_identical)]
    if len(bad):
        raise SystemExit(f"scores or flags differ from detectors.py:\n{bad}")

    per_seed = (models.groupby(["method", "seed"])
                .agg(train_s=("train_s", "sum"), infer_ms=("infer_ms_median", "mean"),
                     size_bytes=("size_bytes", "sum")).reset_index()
                .merge(procs[["method", "seed", "peak_total", "peak_work"]], on=["method", "seed"]))
    models.to_csv(res / "cost_runs.csv", index=False)
    procs.to_csv(res / "cost_processes.csv", index=False)
    (res / "cost_table.md").write_text(cost_md(per_seed, chosen))
    meta = {"environment": d.environment(), "hardware": cpu_and_memory(),
            "host": args.host, "chosen": chosen, "seeds": d.SEEDS, "batch": BATCH,
            "warmup": WARMUP, "repeats": REPEATS,
            "checks": "scores and flags identical to detectors.py for every model",
            "runtime_seconds": round(time.time() - t_start, 1)}
    (res / "cost_meta.json").write_text(json.dumps(meta, indent=2, default=int))
    print((res / "cost_table.md").read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows")
    ap.add_argument("--results")
    ap.add_argument("--host", default=None, help="host CPU and memory, as text")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--method")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--inputs")
    ap.add_argument("--structural")
    ap.add_argument("--cutoff", type=float)
    args = ap.parse_args()
    if args.worker:
        worker(args)
    else:
        parent(args)


if __name__ == "__main__":
    main()
