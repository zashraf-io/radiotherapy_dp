"""Single entry point for the Radiotherapy Fractionation DP Planner.

Usage:
    python main.py          # Launch PySide6 desktop GUI (default)
    python main.py demo     # Run live 3-day DP + Greedy demo
    python main.py sweep    # Run parameter sensitivity sweeps
"""

import sys

from core.backtracking import reconstruct_schedule
from core.contract import get_benchmark_params
from core.dp_solver import compute_dp_tables
from core.greedy_baselines import solve_greedy_efficiency, solve_greedy_max_kill


def run_demo():
    """Run and print the live 3-day DP vs. Greedy CLI benchmark."""
    params = get_benchmark_params()
    dp_table, choice_table = compute_dp_tables(params)
    dp_res = reconstruct_schedule(params, dp_table, choice_table)
    gr_kill = solve_greedy_max_kill(params)
    gr_eff = solve_greedy_efficiency(params)

    print("=" * 68)
    print(f"CASE: {params['case_name']}")
    print(f"T={params['T']}, M_max={params['M_max']}, R={params['R']}, s0={params['s0']}")
    print("=" * 68)

    print("\nLive 4x6 Bottom-Up DP Table (rows t=0..T, cols s=0..M_max):")
    for t, row in enumerate(dp_res["dp_table"]):
        label = f"t={t} " if t < params["T"] else "base"
        print(f"  {label} | " + " ".join(f"{val:>5.1f}" for val in row))

    print("\nDP Optimal Schedule:       ", dp_res["schedule_gy"], "-> Total Kill =", dp_res["max_kill"])
    print("Greedy (Max-Kill) Live:    ", gr_kill["schedule_gy"], "-> Total Kill =", gr_kill["max_kill"])
    print("Greedy (Max-Eff) Live:     ", gr_eff["schedule_gy"], "-> Total Kill =", gr_eff["max_kill"])


if __name__ == "__main__":
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "gui"
    if mode == "demo":
        run_demo()
    elif mode == "sweep":
        from experiments.parameter_sweeps import run_all_sweeps
        run_all_sweeps()
    else:
        from ui.gui_app import launch_gui
        launch_gui()
