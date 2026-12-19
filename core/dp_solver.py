"""Bottom-up 2D Dynamic Programming solver.

Role 2: Fill dp_table (T+1 x M_max+1) and choice_table (T x M_max+1) bottom-up.
"""

from core.constants import EPS
from core.contract import compute_next_toxicity, is_dose_feasible, validate_params


def compute_dp_tables(params):
    """Build dp_table and choice_table bottom-up without recursion.

    - Call validate_params(params) first.
    - dp_table[T][s] = 0.0 for all s in 0..M_max (base case).
    - Loop t from T - 1 down to 0, s from 0 to M_max, k from 0 to len(doses) - 1.
    - Check is_dose_feasible(s, tox[k], M_max) BEFORE computing next toxicity.
    - Keep smaller k on ties using `candidate_kill > best_kill + EPS` (ALARA).
    - Return (dp_table, choice_table).
    """
    # TODO (Member 2): Implement bottom-up DP table filling
    raise NotImplementedError("TODO (Member 2): Implement compute_dp_tables in core/dp_solver.py")
