"""Run the complete Part-3 pipeline in order.

    python src/run_pipeline.py            # acquire (simulated) -> ... -> figures
    python src/run_pipeline.py --no-sim   # keep data/raw as it is (real rig data)

Each stage is an independent module and can also be executed on its own.
"""

from __future__ import annotations

import runpy
import sys
import time
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STAGES = [
    ("import_external.py", "Part 3.1  import public dataset (1-min -> 30-min)"),
    ("preprocess.py", "Part 3.2  cleaning and normalisation"),
    ("analyze.py", "Part 3.3  descriptive statistics and figures"),
    ("evaluate.py", "Part 3.4  model training, 12-h forecasts, evaluation"),
    ("plot_burndown.py", "Part 1    sprint burndown figure"),
    ("plot_diagrams.py", "Part 3.5  architecture and wiring diagrams"),
]


def main() -> None:
    skip_sim = "--no-sim" in sys.argv
    t_start = time.perf_counter()
    for script, label in STAGES:
        if skip_sim and script == "import_external.py":
            print(f"\n=== {label}  [skipped] ===")
            continue
        print(f"\n=== {label} ===")
        t0 = time.perf_counter()
        runpy.run_path(str(HERE / script), run_name="__main__")
        print(f"--- {script} finished in {time.perf_counter() - t0:.1f}s")
    print(f"\nPipeline finished in {time.perf_counter() - t_start:.1f}s")
    print("Results: data/, figures/, out/model_metrics.json")


if __name__ == "__main__":
    main()
