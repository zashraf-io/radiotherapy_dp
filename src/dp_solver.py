"""Bottom-up 2D Dynamic Programming tabulation engine.

Assigned Owner: Member 2
"""

from src.constants import EPS
from src.contract import (
    FractionationParams,
    compute_next_toxicity,
    is_dose_feasible,
    validate_params,
)


def compute_dp_tables(
    params: FractionationParams,
) -> tuple[list[list[float]], list[list[int]]]:
    """Build the bottom-up 2D `dp_table` and `choice_table` without recursion.

    Table specification:
    - Call `validate_params(params)` first.
    - `dp_table` shape: `(T + 1) x (M_max + 1)`, initialized to `0.0` on base row `t = T`.
    - `choice_table` shape: `T x (M_max + 1)`, storing optimal DOSE INDEX `k` (`0 .. len(doses)-1`).
    - Fill backward from `t = T - 1` down to `0`, and across `s = 0 .. M_max`.
    - Tie-breaking (ALARA): scan `k = 0 .. len(doses) - 1` and update best choice ONLY when
      `candidate_kill > best_kill + EPS` so ties deterministically keep the lower dose index `k`.
    """
    # TODO (Member 2): Call validate_params(params), construct dp_table & choice_table bottom-up, and return both.
    raise NotImplementedError("TODO (Member 2): Implement compute_dp_tables in src/dp_solver.py")
