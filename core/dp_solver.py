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
    validate_params(params)

    T = params["T"]
    M_max = params["M_max"]
    recovery = params["R"]
    doses = params["doses"]
    toxicity = params["tox"]
    kill = params["kill"]

    dp_table = [[0.0] * (M_max + 1) for _ in range(T + 1)]
    choice_table = [[0] * (M_max + 1) for _ in range(T)]

    for t in range(T - 1, -1, -1):
        for s in range(M_max + 1):
            best_kill = float("-inf")
            best_k = 0

            for k in range(len(doses)):
                if not is_dose_feasible(s, toxicity[k], M_max):
                    continue

                next_tox = compute_next_toxicity(s, toxicity[k], recovery)
                candidate_kill = kill[k] + dp_table[t + 1][next_tox]

                if candidate_kill > best_kill + EPS:
                    best_kill = candidate_kill
                    best_k = k

            dp_table[t][s] = best_kill
            choice_table[t][s] = best_k

    return dp_table, choice_table
