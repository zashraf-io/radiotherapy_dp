"""Pre-built orchestration facade connecting validation, DP solver, backtracking, and Greedy baselines.

Callers (`main.py`, `gui/app.py`, `tests/test_fractionation.py`, `experiments/parameter_sweeps.py`)
import `solve_dp` and `compare_dp_vs_greedy` from here instead of manually wiring M1, M2, and M3.
"""

from src.contract import FractionationParams, FractionationResult, validate_params


def solve_dp(params: FractionationParams) -> FractionationResult:
    """Run full DP pipeline: validate -> compute_dp_tables (M2) -> reconstruct_optimal_schedule (M3)."""
    from src.backtracking import reconstruct_optimal_schedule
    from src.dp_solver import compute_dp_tables

    validate_params(params)
    dp_table, choice_table = compute_dp_tables(params)
    return reconstruct_optimal_schedule(params, dp_table, choice_table)


def compare_dp_vs_greedy(params: FractionationParams) -> dict[str, FractionationResult]:
    """Run DP alongside both Greedy baselines (M1) on the same validated clinical instance."""
    from src.greedy_baselines import solve_greedy_efficiency, solve_greedy_max_kill

    validate_params(params)
    return {
        "dp": solve_dp(params),
        "greedy_max_kill": solve_greedy_max_kill(params),
        "greedy_efficiency": solve_greedy_efficiency(params),
    }
