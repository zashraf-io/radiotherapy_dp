"""Parameter sensitivity sweeps (R and M_max) and runtime scaling benchmarks.

Role 6: Compare DP vs. Greedy across R and M_max and export PNG charts.
"""

import os
import time

from matplotlib.figure import Figure

from core.constants import EPS, PALETTE
from core.contract import compute_next_toxicity, is_dose_feasible
from core.greedy_baselines import solve_greedy_efficiency, solve_greedy_max_kill
from core.radiobiology import build_lq_dose_tables


def _fallback_dp_kill(params):
    """Local bottom-up DP helper used only if Member 2's solver is still TODO."""
    T = params["T"]
    M_max = params["M_max"]
    R = params["R"]
    tox = params["tox"]
    kill = params["kill"]

    dp = [[0.0] * (M_max + 1) for _ in range(T + 1)]
    for t in range(T - 1, -1, -1):
        for s in range(M_max + 1):
            best = 0.0
            for k in range(len(tox)):
                if is_dose_feasible(s, tox[k], M_max):
                    nxt = compute_next_toxicity(s, tox[k], R)
                    cand = kill[k] + dp[t + 1][nxt]
                    if cand > best + EPS:
                        best = cand
            dp[t][s] = best
    return dp[0][params["s0"]]


def _solve_dp_kill(params):
    """Use live Role 2 compute_dp_tables, falling back if NotImplementedError."""
    try:
        from core.dp_solver import compute_dp_tables

        dp_table, _ = compute_dp_tables(params)
        return dp_table[0][params["s0"]], True
    except NotImplementedError:
        return _fallback_dp_kill(params), False


def _base_lq_params(T=10, M_max=8, R=2, s0=0):
    doses = [0.0, 1.0, 2.0, 3.0]
    tox, kill = build_lq_dose_tables(doses)
    return {
        "case_name": "Sweep Case",
        "T": T,
        "M_max": M_max,
        "R": R,
        "s0": s0,
        "doses": doses,
        "tox": tox,
        "kill": kill,
    }


def _save_comparison_plot(x_vals, dp_vals, gr_kill_vals, gr_eff_vals, xlabel, title, out_path):
    """Save a simple line plot comparing DP vs Greedy."""
    fig = Figure(figsize=(7.5, 4.5), dpi=120, facecolor="white")
    ax = fig.add_subplot(111)
    ax.set_facecolor(PALETTE["bg_light"])
    ax.grid(True, linestyle="--", color=PALETTE["slate_grid"], linewidth=0.8)

    ax.plot(x_vals, dp_vals, marker="o", linewidth=2.2, color=PALETTE["navy"], label="DP Optimal")
    ax.plot(x_vals, gr_kill_vals, marker="s", linestyle="--", color=PALETTE["amber"], label="Greedy (Max-Kill)")
    ax.plot(x_vals, gr_eff_vals, marker="^", linestyle=":", color=PALETTE["emerald"], label="Greedy (Max-Efficiency)")

    ax.set_xlabel(xlabel, fontsize=10, fontweight="bold", color=PALETTE["text_dark"])
    ax.set_ylabel("Total Tumor Kill", fontsize=10, fontweight="bold", color=PALETTE["text_dark"])
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax.set_xticks(x_vals)
    ax.legend(frameon=True, facecolor="white", edgecolor=PALETTE["slate_grid"])
    fig.subplots_adjust(left=0.11, right=0.96, top=0.88, bottom=0.14)
    fig.savefig(out_path)


def run_recovery_sweep(output_dir="figures_out"):
    """Sweep overnight recovery R = 0..5 and plot DP vs Greedy."""
    r_values = list(range(0, 6))
    dp_kills = []
    gr_kills = []
    gr_effs = []
    used_live = True

    for r in r_values:
        params = _base_lq_params(T=10, M_max=8, R=r, s0=0)
        dp_val, is_live = _solve_dp_kill(params)
        used_live = used_live and is_live
        dp_kills.append(dp_val)
        gr_kills.append(solve_greedy_max_kill(params)["max_kill"])
        gr_effs.append(solve_greedy_efficiency(params)["max_kill"])

    out_path = os.path.join(output_dir, "sweep_recovery.png")
    _save_comparison_plot(
        r_values,
        dp_kills,
        gr_kills,
        gr_effs,
        xlabel="Overnight Recovery (R)",
        title="DP vs. Greedy Across Recovery Rate R (T=10, M_max=8)",
        out_path=out_path,
    )
    return {"R": r_values, "dp": dp_kills, "greedy_kill": gr_kills, "greedy_eff": gr_effs, "live": used_live}


def run_mmax_sweep(output_dir="figures_out"):
    """Sweep toxicity ceiling M_max = 3..14 and plot DP vs Greedy."""
    m_values = list(range(3, 15))
    dp_kills = []
    gr_kills = []
    gr_effs = []

    for m_max in m_values:
        params = _base_lq_params(T=10, M_max=m_max, R=2, s0=0)
        dp_val, _ = _solve_dp_kill(params)
        dp_kills.append(dp_val)
        gr_kills.append(solve_greedy_max_kill(params)["max_kill"])
        gr_effs.append(solve_greedy_efficiency(params)["max_kill"])

    out_path = os.path.join(output_dir, "sweep_mmax.png")
    _save_comparison_plot(
        m_values,
        dp_kills,
        gr_kills,
        gr_effs,
        xlabel="Safety Ceiling (M_max)",
        title="DP vs. Greedy Across Toxicity Ceiling M_max (T=10, R=2)",
        out_path=out_path,
    )
    return {"M_max": m_values, "dp": dp_kills, "greedy_kill": gr_kills, "greedy_eff": gr_effs}


def run_runtime_scaling(output_dir="figures_out"):
    """Measure DP runtime vs. table size (T * M_max) and save PNG."""
    sizes = [(10, 10), (20, 15), (30, 20), (40, 25), (50, 30), (60, 40)]
    table_areas = []
    times_ms = []

    for T, M_max in sizes:
        params = _base_lq_params(T=T, M_max=M_max, R=3, s0=0)
        start = time.perf_counter()
        _solve_dp_kill(params)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        table_areas.append(T * M_max)
        times_ms.append(elapsed_ms)

    out_path = os.path.join(output_dir, "runtime_scaling.png")
    fig = Figure(figsize=(7.5, 4.5), dpi=120, facecolor="white")
    ax = fig.add_subplot(111)
    ax.set_facecolor(PALETTE["bg_light"])
    ax.grid(True, linestyle="--", color=PALETTE["slate_grid"], linewidth=0.8)

    ax.plot(table_areas, times_ms, marker="o", linewidth=2.2, color=PALETTE["sky_blue"], label="Measured DP Time")
    ax.set_xlabel("Table Size (T × M_max)", fontsize=10, fontweight="bold", color=PALETTE["text_dark"])
    ax.set_ylabel("Runtime (ms)", fontsize=10, fontweight="bold", color=PALETTE["text_dark"])
    ax.set_title("Empirical DP Runtime Scaling (|D| = 4 doses)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax.legend(frameon=True, facecolor="white", edgecolor=PALETTE["slate_grid"])
    fig.subplots_adjust(left=0.11, right=0.96, top=0.88, bottom=0.14)
    fig.savefig(out_path)

    return {"table_size": table_areas, "runtime_ms": times_ms}


def run_all_sweeps(output_dir="figures_out"):
    """Run R sweep, M_max sweep, and runtime scaling; save PNG charts."""
    os.makedirs(output_dir, exist_ok=True)
    r_res = run_recovery_sweep(output_dir)
    m_res = run_mmax_sweep(output_dir)
    t_res = run_runtime_scaling(output_dir)

    source = "live core/dp_solver.py" if r_res["live"] else "local fallback (Member 2 DP not implemented yet)"
    print(f"Sweeps complete using {source}.")
    print(f"Saved charts to: {output_dir}/ (sweep_recovery.png, sweep_mmax.png, runtime_scaling.png)")
    return {"recovery": r_res, "mmax": m_res, "runtime": t_res}


if __name__ == "__main__":
    run_all_sweeps()
