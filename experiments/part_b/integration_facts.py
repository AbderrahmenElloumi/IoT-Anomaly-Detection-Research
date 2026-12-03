"""Part B, step 4: facts for the integration table (protocol 4.5, section 9 entry 16).

Two modes, each run in its own image:
- sizes: in ida-part-b:2 (the image the experiment ran in), the installed size of
  the libraries each method's code imports, with their installed dependencies,
  and the Python versions those libraries require.
- spark: in the FactoryPulse Spark image, its Python version and which of the
  experiment's libraries it has.

Usage: python integration_facts.py sizes|spark   (prints JSON)
Written for Python 3.8 too, because the Spark image runs it.
"""

import importlib.util
import json
import platform
import re
import sys

# Libraries each method's code imports (cost.py workers; detectors.py).
METHOD_LIBS = {
    "Z-score": ["numpy", "scikit-learn"],          # StandardScaler, then numpy
    "Isolation Forest": ["numpy", "scikit-learn"],
    "Autoencoder": ["numpy", "scikit-learn", "torch"],
}
MODULES = {"numpy": "numpy", "pandas": "pandas", "pyarrow": "pyarrow",
           "scikit-learn": "sklearn", "torch": "torch"}


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def closure(roots):
    """Installed distributions reachable from roots through non-extra requirements."""
    from importlib import metadata
    seen, todo = set(), [norm(r) for r in roots]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue  # requirement not installed (platform marker), not part of the image
        seen.add(name)
        for req in dist.requires or []:
            if "extra ==" in req:
                continue
            todo.append(norm(re.split(r"[ ;<>=!~\[(]", req, 1)[0]))
    return sorted(seen)


def dist_info(name):
    from importlib import metadata
    dist = metadata.distribution(name)
    size = 0
    for f in dist.files or []:
        try:
            size += dist.locate_file(f).stat().st_size
        except OSError:
            pass
    return {"version": dist.version, "requires_python": dist.metadata.get("Requires-Python"),
            "installed_bytes": size}


def sizes():
    dists = {}
    out = {"python": platform.python_version(), "methods": {}}
    for method, roots in METHOD_LIBS.items():
        names = closure(roots)
        for n in names:
            dists.setdefault(n, dist_info(n))
        out["methods"][method] = {"imports": roots, "installed_closure": names,
                                  "installed_bytes": sum(dists[n]["installed_bytes"] for n in names)}
    out["distributions"] = dists
    return out


def spark():
    return {"python": platform.python_version(),
            "present": {k: importlib.util.find_spec(v) is not None for k, v in MODULES.items()}}


if __name__ == "__main__":
    print(json.dumps(sizes() if sys.argv[1] == "sizes" else spark(), indent=2))
