"""Myopic Greedy baselines demonstrating why local choices fail under tissue recovery.

Assigned Owner: Member 1
"""

from src.contract import (
    FractionationParams,
    FractionationResult,
    compute_next_toxicity,
    is_dose_feasible,
    validate_params,
)


def solve_greedy_max_kill(params: FractionationParams) -> FractionationResult:
    """At each session t = 0..T-1, greedily select the feasible dose with maximum immediate kill.

    Must call `validate_params(params)`, satisfy `is_dose_feasible(s, params.tox[k], params.M_max)`
    at every step, and advance `s = compute_next_toxicity(s, params.tox[k], params.R)`.
    """
    # TODO (Member 1): Implement step-by-step myopic max-kill selection and return FractionationResult.
    raise NotImplementedError("TODO (Member 1): Implement solve_greedy_max_kill in src/greedy_baselines.py")


def solve_greedy_efficiency(params: FractionationParams) -> FractionationResult:
    """At each session t = 0..T-1, greedily select the feasible non-zero dose maximizing kill / tox.

    Edge-case rule:
    - If a feasible option has `kill[k] > 0` and `tox[k] == 0`, its efficiency is `float('inf')`.
    - Select rest option `k = 0` only when no positive-kill dose fits beneath `M_max`.
    """
    # TODO (Member 1): Implement step-by-step kill-to-toxicity ratio selection and return FractionationResult.
    raise NotImplementedError("TODO (Member 1): Implement solve_greedy_efficiency in src/greedy_baselines.py")
