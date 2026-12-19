"""Unified entry point for the Radiotherapy Fractionation DP Planner.

Pre-built launcher supporting:
    python main.py --mock    # Run immediately on Day 1 using verified mock fixtures
    python main.py --cli     # Run live DP + Backtracking + Greedy comparison on benchmark
    python main.py --gui     # Launch interactive PySide6 desktop GUI
    python main.py --sweep   # Generate parameter sensitivity figures
"""

import argparse
import sys

from src.contract import (
    get_benchmark_params,
    get_mock_greedy_result,
    get_mock_result,
)


def _print_mock_demo() -> None:
    params = get_benchmark_params()
    dp_res = get_mock_result()
    gr_res = get_mock_greedy_result()

    print("=" * 72)
    print(f"CASE: {params.case_name}")
    print(
        f"Params: T={params.T}, M_max={params.M_max}, R={params.R}, s0={params.s0} | "
        f"Doses(Gy)={params.doses}, Tox={params.tox}, Kill={params.kill}"
    )
    print("=" * 72)
    print("\n[Bottom-Up 2D DP Table] (rows t=0..T, cols s=0..M_max):")
    header = "t / s | " + " ".join(f"{s:>6d}" for s in range(params.M_max + 1))
    print(header)
    print("-" * len(header))
    for t, row in enumerate(dp_res.dp_table):
        label = f"t={t}  " if t < params.T else "base "
        print(f"{label} | " + " ".join(f"{val:>6.1f}" for val in row))

    print("\n[DP Optimal Backtracking Trace]:")
    for line in dp_res.trace_steps:
        print(f"  * {line}")

    print("\n[DP vs. Greedy Summary]:")
    print(f"  DP Schedule (Gy)     : {dp_res.schedule_gy} -> Total Tumor Kill = {dp_res.max_kill:.1f}")
    print(f"  Greedy Schedule (Gy) : {gr_res.schedule_gy} -> Total Tumor Kill = {gr_res.max_kill:.1f}")
    gain_pct = 100.0 * (dp_res.max_kill - gr_res.max_kill) / gr_res.max_kill
    print(f"  DP Clinical Gain     : +{dp_res.max_kill - gr_res.max_kill:.1f} (+{gain_pct:.1f}%)")


def _run_live_cli() -> None:
    from src.backtracking import format_backtracking_report
    from src.pipeline import compare_dp_vs_greedy

    params = get_benchmark_params()
    results = compare_dp_vs_greedy(params)
    dp_res = results["dp"]
    gr_kill = results["greedy_max_kill"]
    gr_eff = results["greedy_efficiency"]

    print(format_backtracking_report(dp_res))
    print(f"Greedy (Max-Kill)       : {gr_kill.schedule_gy} -> {gr_kill.max_kill:.2f}")
    print(f"Greedy (Max-Efficiency) : {gr_eff.schedule_gy} -> {gr_eff.max_kill:.2f}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Optimal Radiotherapy Fractionation & Organ Toxicity Control via DP"
    )
    parser.add_argument("--mock", action="store_true", help="Run Day-1 verified mock demo")
    parser.add_argument("--cli", action="store_true", help="Run live DP vs. Greedy CLI benchmark")
    parser.add_argument("--gui", action="store_true", help="Launch PySide6 desktop GUI visualizer")
    parser.add_argument("--sweep", action="store_true", help="Run parameter sensitivity sweeps")
    args = parser.parse_args()

    if args.gui:
        from gui.app import launch_gui
        launch_gui()
        return 0
    if args.sweep:
        from experiments.parameter_sweeps import run_all_sweeps
        run_all_sweeps()
        return 0
    if args.cli:
        _run_live_cli()
        return 0

    _print_mock_demo()
    return 0


if __name__ == "__main__":
    sys.exit(main())
