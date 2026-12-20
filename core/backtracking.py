"""O(T) optimal schedule reconstruction and readable step formatting.

Role 3: Walk forward from s0 using choice_table and build the result dict.
"""

from core.contract import compute_next_toxicity


def reconstruct_schedule(params, dp_table, choice_table):
    """Reconstruct the optimal daily regimen from s0 in O(T) time and return a result dict."""
    T = params.T

    # --- dose lookup -----------------------------------------------------------
    # Prefer an explicit dose list (k is an index); otherwise k IS the dose value.
    doses_list = getattr(params, "doses", None) or getattr(params, "dose_levels", None)

    def _dose_of(k):
        return doses_list[k] if doses_list is not None else k

    # --- initial toxicity ------------------------------------------------------
    pre_tox = float(getattr(params, "initial_tox", 0.0))
    tox = pre_tox
    peak_tox = pre_tox

    # --- walk forward ----------------------------------------------------------
    s = params.s0
    trace_steps = []
    schedule = []
    choices = []

    for t in range(T):
        k = choice_table[t][s]
        dose = _dose_of(k)

        # Single-fraction toxicity update via the shared contract.
        # Assumes: compute_next_toxicity(params, current_tox, dose) -> next_tox
        tox = compute_next_toxicity(params, tox, dose)
        if tox > peak_tox:
            peak_tox = tox

        trace_steps.append({
            "t": t,
            "state": s,                              # pre-session
            "k": k,
            "dose": dose,
            "peak_tox": s + tox_added,               # acute peak = s + Tox[k]
            "post_tox": tox,                         # after repair
        })
        schedule.append(dose)
        choices.append(k)

        s = s + dose  # <<< state transition (cumulative dose)

    # --- optimal value from the DP table --------------------------------------
    total_kill = None
    try:
        total_kill = dp_table[0][params.s0]
    except (TypeError, IndexError, KeyError):
        try:
            total_kill = dp_table[0].get(params.s0)
        except Exception:
            total_kill = None

    return {
        "schedule": schedule,
        "choices": choices,
        "total_kill": total_kill,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": tox,
        "trace_steps": trace_steps,
        "final_state": s,
        "T": T,
    }


def format_trace(result):
    """Return a clean multi-line string showing the backtracked schedule and total tumor kill."""
    schedule = result["schedule"]
    trace_steps = result["trace_steps"]

    total_dose = sum(schedule)
    total_kill = result["total_kill"]

    lines = []
    lines.append("Optimal Radiotherapy Fractionation - Backtracked Schedule")
    lines.append("=" * 58)
    lines.append(f"Fractions (T) : {len(schedule)}")
    lines.append(f"Total dose    : {total_dose}")
    lines.append(
        "Total kill    : "
        + (f"{total_kill:.4f}" if total_kill is not None else "n/a")
    )
    lines.append(f"Pre-tox       : {result['pre_tox']:.3f}")
    lines.append(f"Peak tox      : {result['peak_tox']:.3f}")
    lines.append(f"Post-tox      : {result['post_tox']:.3f}")
    lines.append("-" * 58)
    lines.append(f"{'t':>3} | {'state':>6} | {'k':>3} | {'dose':>6} | {'tox':>7}")
    lines.append("-" * 58)
    for step in trace_steps:
        lines.append(
            f"{step['t']:>3} | {step['state']:>6} | {step['k']:>3} | "
            f"{step['dose']:>6} | {step['tox']:>7.3f}"
        )
    lines.append("=" * 58)
    return "\n".join(lines)
