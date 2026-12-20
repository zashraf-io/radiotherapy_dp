"""Simple Greedy baseline solvers for radiotherapy fractionation.

Role 1 (Implemented): Two plain, independent Greedy strategies to compare against DP:
  1) solve_greedy_max_kill(params): picks the safe dose with highest immediate kill.
  2) solve_greedy_efficiency(params): picks the safe dose with highest (kill / tox).
"""

from core.constants import EPS
from core.contract import (
    compute_next_toxicity,
    get_benchmark_params,
    is_dose_feasible,
    validate_params,
)


def solve_greedy_max_kill(params):
    """At each session, pick the safe dose with the highest immediate tumor kill."""
    validate_params(params)

    current_tox = params["s0"]
    total_kill = 0.0
    dose_indices = []
    schedule_gy = []
    pre_tox = []
    peak_tox = []
    post_tox = []
    trace_steps = []

    for day in range(params["T"]):
        best_k = 0
        best_kill = -1.0

        # Check all dose options and pick the feasible one with largest immediate kill
        for k in range(len(params["doses"])):
            if not is_dose_feasible(current_tox, params["tox"][k], params["M_max"]):
                continue

            if params["kill"][k] > best_kill + EPS:
                best_kill = params["kill"][k]
                best_k = k

        # Record today's choice and update toxicity for tomorrow
        chosen_gy = params["doses"][best_k]
        chosen_tox = params["tox"][best_k]
        chosen_kill = params["kill"][best_k]
        day_peak = current_tox + chosen_tox
        next_tox = compute_next_toxicity(current_tox, chosen_tox, params["R"])

        dose_indices.append(best_k)
        schedule_gy.append(chosen_gy)
        pre_tox.append(current_tox)
        peak_tox.append(day_peak)
        post_tox.append(next_tox)
        total_kill += chosen_kill
        trace_steps.append(
            f"Session {day + 1} (t={day}): start_tox={current_tox} -> "
            f"pick idx={best_k} ({chosen_gy:.1f} Gy, +{chosen_tox} tox, +{chosen_kill:.1f} kill) -> "
            f"peak={day_peak} <= {params['M_max']} -> recover -{params['R']} -> next={next_tox}"
        )
        current_tox = next_tox

    return {
        "method_name": "Greedy (Max-Kill)",
        "max_kill": total_kill,
        "dose_indices": dose_indices,
        "schedule_gy": schedule_gy,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": post_tox,
        "trace_steps": trace_steps,
        "dp_table": [],
        "choice_table": [],
    }


def solve_greedy_efficiency(params):
    """At each session, pick the safe dose with the highest (kill / tox) ratio."""
    validate_params(params)

    current_tox = params["s0"]
    total_kill = 0.0
    dose_indices = []
    schedule_gy = []
    pre_tox = []
    peak_tox = []
    post_tox = []
    trace_steps = []

    for day in range(params["T"]):
        best_k = 0
        best_ratio = -1.0

        # Check all dose options and pick the feasible one with best kill-to-toxicity ratio
        for k in range(len(params["doses"])):
            added_tox = params["tox"][k]
            dose_kill = params["kill"][k]

            if not is_dose_feasible(current_tox, added_tox, params["M_max"]):
                continue

            if dose_kill == 0.0:
                ratio = 0.0
            elif added_tox == 0:
                ratio = float("inf")
            else:
                ratio = dose_kill / added_tox

            if ratio > best_ratio + EPS:
                best_ratio = ratio
                best_k = k

        # Record today's choice and update toxicity for tomorrow
        chosen_gy = params["doses"][best_k]
        chosen_tox = params["tox"][best_k]
        chosen_kill = params["kill"][best_k]
        day_peak = current_tox + chosen_tox
        next_tox = compute_next_toxicity(current_tox, chosen_tox, params["R"])

        dose_indices.append(best_k)
        schedule_gy.append(chosen_gy)
        pre_tox.append(current_tox)
        peak_tox.append(day_peak)
        post_tox.append(next_tox)
        total_kill += chosen_kill
        trace_steps.append(
            f"Session {day + 1} (t={day}): start_tox={current_tox} -> "
            f"pick idx={best_k} ({chosen_gy:.1f} Gy, +{chosen_tox} tox, +{chosen_kill:.1f} kill) -> "
            f"peak={day_peak} <= {params['M_max']} -> recover -{params['R']} -> next={next_tox}"
        )
        current_tox = next_tox

    return {
        "method_name": "Greedy (Max-Efficiency)",
        "max_kill": total_kill,
        "dose_indices": dose_indices,
        "schedule_gy": schedule_gy,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": post_tox,
        "trace_steps": trace_steps,
        "dp_table": [],
        "choice_table": [],
    }


if __name__ == "__main__":
    bench = get_benchmark_params()
    r1 = solve_greedy_max_kill(bench)
    r2 = solve_greedy_efficiency(bench)
    print(r1["method_name"], "->", r1["schedule_gy"], "| Total Kill =", r1["max_kill"])
    print(r2["method_name"], "->", r2["schedule_gy"], "| Total Kill =", r2["max_kill"])
