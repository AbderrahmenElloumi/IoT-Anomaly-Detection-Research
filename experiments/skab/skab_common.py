"""SKAB extension: split of the windows into training, validation and test (entry 17).

The detectors, grids, metrics and tuning rule are Part B's (part_b/detectors.py,
part_b/tune.py). Only the loader differs: Part B splits by time, SKAB by the
first 400 rows of each file and by file.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "part_b"))
import detectors as d  # noqa: E402

FOLDERS = ["valve1", "valve2", "other"]


def file_split(files, seed):
    """Per folder, shuffle the anomaly files with the seed and split in halves."""
    rng = np.random.default_rng(seed)
    val, test = [], []
    for folder in FOLDERS:
        names = sorted(f for f in files if f.startswith(folder + "/"))
        names = [names[i] for i in rng.permutation(len(names))]
        half = len(names) // 2
        val += names[:half]
        test += names[half:]
    return set(val), set(test)


def load_windows(windows_dir, seed, length):
    """Same interface as detectors.load_windows: adds the column part."""
    w = pd.read_parquet(Path(windows_dir) / f"windows-L{length}.parquet")
    anomaly_files = sorted(set(w.loc[w.folder != "anomaly-free", "file"]))
    val, test = file_split(anomaly_files, seed)
    part = np.where(w["in_first_rows"], "train",
                    np.where(w["file"].isin(val), "val",
                             np.where(w["file"].isin(test), "test", "none")))
    if (part == "none").any():
        raise RuntimeError("window without a part")
    w["part"] = part
    return w


def use_skab_loader():
    """Point Part B's code at the SKAB loader (detectors.load_windows is the only
    function that knows how the data is split)."""
    d.load_windows = load_windows
