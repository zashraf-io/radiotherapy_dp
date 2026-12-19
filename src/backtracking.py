"""O(T) optimal dose schedule reconstruction and human-readable step formatting.

Assigned Owner: Member 3
"""

from src.contract import (
    FractionationParams,
    FractionationResult,
    compute_next_toxicity,
)


def reconstruct_optimal_schedule(
    params: FractionationParams,
    dp_table: list[list[float]],
    choice_table: list[list[int]],
) -> FractionationResult:
    """Reconstruct the optimal daily regimen from `s0` using `choice_table` in O(T) time.

    Starting at `s = params.s0`, iterate `t = 0 .. params.T - 1`:
    1. Read chosen option index `k = choice_table[t][s]`.
    2. Record `schedule_gy`, `pre_tox`, `peak_tox = s + params.tox[k]`,
       `post_tox = compute_next_toxicity(s, params.tox[k], params.R)`, and a formatted `trace_steps` line.
    3. Advance `s = post_tox`.
    """
    # TODO (Member 3): Implement forward O(T) backtracking pass and populate FractionationResult.
    raise NotImplementedError("TODO (Member 3): Implement reconstruct_optimal_schedule in src/backtracking.py")


def format_backtracking_report(result: FractionationResult) -> str:
    """Return a clean multi-line terminal/GUI summary of the backtracked schedule."""
    # TODO (Member 3): Format header, session-by-session trace_steps, and total tumor kill summary.
    raise NotImplementedError("TODO (Member 3): Implement format_backtracking_report in src/backtracking.py")
