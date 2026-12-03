# Hardware and software

- Host: 13th Gen Intel(R) Core(TM) i7-13650HX; 14 cores, 20 logical; 23.7 GB RAM; Windows 11 Pro 10.0.26200; Docker Desktop on WSL2.
- CPU seen in the containers: 13th Gen Intel(R) Core(TM) i7-13650HX; WSL2 virtual machine memory 11.5 GiB.
- Platform in the containers: Linux-6.18.40.1-microsoft-standard-WSL2-x86_64-with-glibc2.41.
- Part A and Part B detectors: Python 3.11.18, numpy 2.1.3, pandas 2.2.3, scikit-learn 1.5.2, torch 2.5.1+cpu, 1 thread.
- Container limits: Part A, windows, tuning, test and cost runs 2 CPUs and 2 GB (cost run cgroup: cpu.max `200000 100000`, memory.max `2147483648`); pipeline limits in `part_b/data/runs/environment-pipeline.json`.
- Seeds: Part A 0 to 9; Part B simulator seed = model seed = 0, 1, 2.
- Sources: `part_a/results/run_meta.json`, `part_b/results/tuning_meta.json`, `test_meta.json`, `cost_meta.json`, `part_b/data/runs/windows-meta.json`.
