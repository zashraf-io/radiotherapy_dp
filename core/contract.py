"""Shared plain-dict contract, input validator, helper transitions, and mock results.

Pre-built foundation file. Every module passes plain Python dicts:

1) `params` dict keys:
   {
       "case_name": str,
       "T": int,            # Number of daily sessions (>= 1)
       "M_max": int,        # Maximum allowed acute OAR toxicity (>= 0)
       "R": int,            # Overnight tissue toxicity recovery (>= 0)
       "s0": int,           # Starting toxicity before Day 1 (0 <= s0 <= M_max)
       "doses": list[float],# Discrete doses in Gy, starting with 0.0
       "tox": list[int],    # Integer acute toxicity per dose, starting with 0
       "kill": list[float], # Tumor kill per dose, starting with 0.0
   }

2) `result` dict keys:
   {
       "method_name": str,
       "max_kill": float,
       "dose_indices": list[int],
       "schedule_gy": list[float],
       "pre_tox": list[int],
       "peak_tox": list[int],
       "post_tox": list[int],
       "trace_steps": list[str],
       "dp_table": list[list[float]],      # Shape (T + 1) x (M_max + 1), empty for Greedy
       "choice_table": list[list[int]],    # Shape T x (M_max + 1), stores dose INDEX k
   }
"""

from core.constants import BENCHMARK_3DAY_PARAMS


def validate_params(params):
    """Check that `params` has valid clinical and mathematical values."""
    T = params["T"]
    M_max = params["M_max"]
    R = params["R"]
    s0 = params["s0"]
    doses = params["doses"]
    tox = params["tox"]
    kill = params["kill"]

    if not isinstance(T, int) or T < 1:
        raise ValueError(f"T must be an integer >= 1 (got {T}).")
    if not isinstance(M_max, int) or M_max < 0:
        raise ValueError(f"M_max must be an integer >= 0 (got {M_max}).")
    if not isinstance(R, int) or R < 0:
        raise ValueError(f"R must be an integer >= 0 (got {R}).")
    if not isinstance(s0, int) or s0 < 0 or s0 > M_max:
        raise ValueError(f"s0 must be an integer between 0 and M_max={M_max} (got {s0}).")

    if len(doses) == 0 or not (len(doses) == len(tox) == len(kill)):
        raise ValueError("doses, tox, and kill must be non-empty lists of the same length.")

    if doses[0] != 0.0 or tox[0] != 0 or kill[0] != 0.0:
        raise ValueError("Option 0 must be a rest day: doses[0]=0.0, tox[0]=0, kill[0]=0.0.")

    for i in range(len(doses)):
        if doses[i] < 0 or tox[i] < 0 or kill[i] < 0:
            raise ValueError(f"Negative value found at option index {i}.")
        if not isinstance(tox[i], int):
            raise ValueError(f"tox[{i}] must be an integer.")


def is_dose_feasible(current_tox, added_tox, m_max):
    """Return True if acute toxicity during irradiation stays <= m_max."""
    return (current_tox + added_tox) <= m_max


def compute_next_toxicity(current_tox, added_tox, recovery):
    """Return starting toxicity for the next session after overnight recovery."""
    return max(0, current_tox + added_tox - recovery)


def get_benchmark_params():
    """Return a fresh copy of the 3-day slide benchmark dict."""
    return {
        "case_name": BENCHMARK_3DAY_PARAMS["case_name"],
        "T": BENCHMARK_3DAY_PARAMS["T"],
        "M_max": BENCHMARK_3DAY_PARAMS["M_max"],
        "R": BENCHMARK_3DAY_PARAMS["R"],
        "s0": BENCHMARK_3DAY_PARAMS["s0"],
        "doses": list(BENCHMARK_3DAY_PARAMS["doses"]),
        "tox": list(BENCHMARK_3DAY_PARAMS["tox"]),
        "kill": list(BENCHMARK_3DAY_PARAMS["kill"]),
    }


def get_mock_dp_result():
    """Return the verified DP result for the 3-day benchmark (for Day-1 GUI/plot work)."""
    return {
        "method_name": "Dynamic Programming",
        "max_kill": 33.0,
        "dose_indices": [1, 1, 1],
        "schedule_gy": [1.0, 1.0, 1.0],
        "pre_tox": [0, 1, 2],
        "peak_tox": [3, 4, 5],
        "post_tox": [1, 2, 3],
        "trace_steps": [
            "Session 1 (t=0): start_tox=0 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak=3 <= 5 -> recover -2 -> next=1",
            "Session 2 (t=1): start_tox=1 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak=4 <= 5 -> recover -2 -> next=2",
            "Session 3 (t=2): start_tox=2 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak=5 <= 5 -> recover -2 -> next=3",
        ],
        "dp_table": [
            [33.0, 30.0, 22.0, 22.0, 19.0, 11.0],  # t = 0
            [22.0, 22.0, 19.0, 11.0, 11.0, 0.0],   # t = 1
            [19.0, 11.0, 11.0, 0.0, 0.0, 0.0],     # t = 2
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],        # t = 3 (base case)
        ],
        "choice_table": [
            [1, 1, 0, 0, 0, 0],  # t = 0
            [1, 1, 0, 0, 0, 0],  # t = 1
            [2, 1, 1, 0, 0, 0],  # t = 2
        ],
    }


def get_mock_greedy_result():
    """Return the Greedy counterexample result (30.0 vs. DP 33.0) on the 3-day benchmark."""
    return {
        "method_name": "Greedy (Max-Kill / Max-Efficiency)",
        "max_kill": 30.0,
        "dose_indices": [2, 0, 1],
        "schedule_gy": [2.0, 0.0, 1.0],
        "pre_tox": [0, 3, 1],
        "peak_tox": [5, 3, 4],
        "post_tox": [3, 1, 2],
        "trace_steps": [
            "Session 1 (t=0): start_tox=0 -> pick idx=2 (2.0 Gy, +5 tox, +19.0 kill) -> peak=5 <= 5 -> recover -2 -> next=3",
            "Session 2 (t=1): start_tox=3 -> pick idx=0 (0.0 Gy, +0 tox, +0.0 kill) -> peak=3 <= 5 -> recover -2 -> next=1",
            "Session 3 (t=2): start_tox=1 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak=4 <= 5 -> recover -2 -> next=2",
        ],
        "dp_table": [],
        "choice_table": [],
    }
