"""Reconstruct and format an optimal schedule from the DP choice table."""

from core.contract import (
    compute_next_toxicity,
    is_dose_feasible,
    validate_params,
)


def reconstruct_schedule(params, dp_table, choice_table):
    """Return the optimal schedule by following choices from the initial state."""
    validate_params(params)

    T = params["T"]
    M_max = params["M_max"]
    doses = params["doses"]
    toxicity = params["tox"]
    kill = params["kill"]

    if len(dp_table) != T + 1 or any(len(row) != M_max + 1 for row in dp_table):
        raise ValueError(
            f"dp_table must have shape ({T + 1}, {M_max + 1})."
        )
    if len(choice_table) != T or any(
        len(row) != M_max + 1 for row in choice_table
    ):
        raise ValueError(
            f"choice_table must have shape ({T}, {M_max + 1})."
        )

    state = params["s0"]
    dose_indices = []
    schedule_gy = []
    pre_tox = []
    peak_tox = []
    post_tox = []
    trace_steps = []

    for t in range(T):
        k = choice_table[t][state]
        if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < len(doses):
            raise ValueError(
                f"choice_table[{t}][{state}] must be a valid dose index."
            )

        added_tox = toxicity[k]
        if not is_dose_feasible(state, added_tox, M_max):
            raise ValueError(
                f"choice_table[{t}][{state}] selects an infeasible dose."
            )

        dose_gy = doses[k]
        dose_kill = kill[k]
        day_peak = state + added_tox
        next_state = compute_next_toxicity(state, added_tox, params["R"])

        dose_indices.append(k)
        schedule_gy.append(dose_gy)
        pre_tox.append(state)
        peak_tox.append(day_peak)
        post_tox.append(next_state)
        trace_steps.append(
            f"Session {t + 1} (t={t}): start_tox={state} -> "
            f"pick idx={k} ({dose_gy:.1f} Gy, +{added_tox} tox, "
            f"+{dose_kill:.1f} kill) -> peak={day_peak} <= {M_max} -> "
            f"recover -{params['R']} -> next={next_state}"
        )
        state = next_state

    return {
        "method_name": "Dynamic Programming",
        "max_kill": float(dp_table[0][params["s0"]]),
        "dose_indices": dose_indices,
        "schedule_gy": schedule_gy,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": post_tox,
        "trace_steps": trace_steps,
        "dp_table": dp_table,
        "choice_table": choice_table,
    }


def format_trace(result):
    """Format a standard result dictionary as a readable schedule trace."""
    schedule = result["schedule_gy"]
    trace_steps = result["trace_steps"]

    lines = [
        "Optimal Radiotherapy Fractionation - Backtracked Schedule",
        "=" * 58,
        f"Fractions (T) : {len(schedule)}",
        f"Total dose    : {sum(schedule):.1f} Gy",
        f"Total kill    : {result['max_kill']:.4f}",
        f"Pre-tox       : {result['pre_tox']}",
        f"Peak tox      : {result['peak_tox']}",
        f"Post-tox      : {result['post_tox']}",
        "-" * 58,
    ]
    lines.extend(trace_steps)
    lines.append("=" * 58)
    return "\n".join(lines)
