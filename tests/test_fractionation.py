"""Automated clinical, edge-case, validation, and brute-force tests (pytest).

Role 5: Provides an independent recursive brute-force oracle (T <= 6) and verifies
clinical presets, safety invariants, edge cases, input validation, and DP optimality.
"""

import random
from typing import Any

import pytest

from core.backtracking import reconstruct_schedule
from core.constants import EPS
from core.contract import (
    compute_next_toxicity,
    get_benchmark_params,
    get_mock_dp_result,
    is_dose_feasible,
    validate_params,
)
from core.dp_solver import compute_dp_tables
from tests.clinical_presets import get_clinical_presets

MAX_BRUTE_FORCE_T = 6


# ---------------------------------------------------------------------------
# Independent Recursive Brute-Force Oracle (T <= 6)
# ---------------------------------------------------------------------------


def solve_brute_force(params: dict[str, Any]) -> dict[str, Any]:
    """Exhaustive recursive O(|D|^T) oracle for small horizons (T <= 6).

    Tries every feasible dose sequence without memoization or DP tables,
    enforcing acute safety before recovery (Rule 2) and ALARA tie-breaking (Rule 3).
    """
    validate_params(params)

    horizon = params["T"]
    if horizon > MAX_BRUTE_FORCE_T:
        raise ValueError(
            f"solve_brute_force is restricted to T <= {MAX_BRUTE_FORCE_T} (got T={horizon})."
        )

    m_max = params["M_max"]
    recovery = params["R"]
    doses = params["doses"]
    tox = params["tox"]
    kill = params["kill"]

    def _search(day: int, current_tox: int) -> tuple[float, list[int]]:
        if day == horizon:
            return 0.0, []

        best_kill = -1.0
        best_indices: list[int] = []
        for k in range(len(doses)):
            if not is_dose_feasible(current_tox, tox[k], m_max):
                continue
            next_tox = compute_next_toxicity(current_tox, tox[k], recovery)
            future_kill, future_indices = _search(day + 1, next_tox)
            candidate_kill = kill[k] + future_kill
            if candidate_kill > best_kill + EPS:
                best_kill = candidate_kill
                best_indices = [k] + future_indices

        return best_kill, best_indices

    max_kill, dose_indices = _search(0, params["s0"])

    # Trace the winning schedule forward to populate the standard result dict
    current_tox = params["s0"]
    schedule_gy: list[float] = []
    pre_tox: list[int] = []
    peak_tox: list[int] = []
    post_tox: list[int] = []
    trace_steps: list[str] = []

    for day, k in enumerate(dose_indices):
        day_peak = current_tox + tox[k]
        next_tox = compute_next_toxicity(current_tox, tox[k], recovery)
        schedule_gy.append(doses[k])
        pre_tox.append(current_tox)
        peak_tox.append(day_peak)
        post_tox.append(next_tox)
        trace_steps.append(
            f"Session {day + 1} (t={day}): start_tox={current_tox} -> "
            f"pick idx={k} ({doses[k]:.1f} Gy, +{tox[k]} tox, +{kill[k]:.1f} kill) -> "
            f"peak={day_peak} <= {m_max} -> recover -{recovery} -> next={next_tox}"
        )
        current_tox = next_tox

    return {
        "method_name": "Brute Force (Exhaustive Oracle)",
        "max_kill": max_kill,
        "dose_indices": dose_indices,
        "schedule_gy": schedule_gy,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": post_tox,
        "trace_steps": trace_steps,
        "dp_table": [],
        "choice_table": [],
    }


# ---------------------------------------------------------------------------
# Small Test Helpers
# ---------------------------------------------------------------------------


def _load_greedy_solvers():
    """Import Role 1 greedy solvers lazily so collection still runs if core import breaks."""
    from core.greedy_baselines import solve_greedy_efficiency, solve_greedy_max_kill

    return solve_greedy_max_kill, solve_greedy_efficiency


def _solve_dp(params: dict[str, Any]) -> dict[str, Any]:
    """Run the real bottom-up DP solver and backtracking pipeline."""
    dp_table, choice_table = compute_dp_tables(params)
    return reconstruct_schedule(params, dp_table, choice_table)


def _assert_schedule_invariants(params: dict[str, Any], result: dict[str, Any]) -> None:
    """Verify all clinical safety, state-transition, and objective invariants."""
    horizon = params["T"]
    m_max = params["M_max"]
    recovery = params["R"]
    doses = params["doses"]
    tox = params["tox"]
    kill = params["kill"]

    assert len(result["dose_indices"]) == horizon
    assert len(result["schedule_gy"]) == horizon
    assert len(result["pre_tox"]) == horizon
    assert len(result["peak_tox"]) == horizon
    assert len(result["post_tox"]) == horizon
    assert result["pre_tox"][0] == params["s0"]

    total_kill = 0.0
    for day in range(horizon):
        k = result["dose_indices"][day]
        assert isinstance(k, int)
        assert 0 <= k < len(doses)
        assert result["schedule_gy"][day] == pytest.approx(doses[k], abs=EPS)

        expected_peak = result["pre_tox"][day] + tox[k]
        expected_post = max(0, expected_peak - recovery)
        assert result["peak_tox"][day] == expected_peak
        assert result["peak_tox"][day] <= m_max
        assert result["post_tox"][day] == expected_post
        if day + 1 < horizon:
            assert result["pre_tox"][day + 1] == result["post_tox"][day]

        total_kill += kill[k]

    assert total_kill == pytest.approx(result["max_kill"], abs=EPS)


def _make_random_cases(count: int = 50, seed: int = 42) -> list[dict[str, Any]]:
    """Build deterministic valid random test cases with T in 1..6."""
    rng = random.Random(seed)
    cases: list[dict[str, Any]] = []

    for i in range(count):
        horizon = rng.randint(1, MAX_BRUTE_FORCE_T)
        m_max = rng.randint(0, 12)
        recovery = rng.randint(0, max(1, m_max // 2))
        s0 = rng.randint(0, m_max)
        num_positive_doses = rng.randint(2, 3)

        doses = [0.0] + [round(0.5 * step, 1) for step in range(1, num_positive_doses + 1)]
        tox = [0] + sorted(rng.randint(1, max(1, m_max + 2)) for _ in range(num_positive_doses))
        kill = [0.0] + sorted(
            round(rng.uniform(0.5, 20.0), 2) for _ in range(num_positive_doses)
        )
        cases.append(
            {
                "case_name": f"Random Case #{i + 1}",
                "T": horizon,
                "M_max": m_max,
                "R": recovery,
                "s0": s0,
                "doses": doses,
                "tox": tox,
                "kill": kill,
            }
        )

    return cases


# ---------------------------------------------------------------------------
# 1. Verified Benchmark Ground-Truth Tests
# ---------------------------------------------------------------------------


def test_brute_force_benchmark_matches_ground_truth():
    # Arrange
    params = get_benchmark_params()

    # Act
    result = solve_brute_force(params)

    # Assert
    assert result["max_kill"] == pytest.approx(33.0, abs=EPS)
    assert result["dose_indices"] == [1, 1, 1]
    assert result["schedule_gy"] == [1.0, 1.0, 1.0]
    _assert_schedule_invariants(params, result)


def test_brute_force_rejects_horizon_above_limit():
    # Arrange
    params = get_benchmark_params()
    params["T"] = MAX_BRUTE_FORCE_T + 1

    # Act & Assert
    with pytest.raises(ValueError):
        solve_brute_force(params)


def test_greedy_baselines_benchmark_matches_counterexample():
    # Arrange
    params = get_benchmark_params()
    solve_greedy_max_kill, solve_greedy_efficiency = _load_greedy_solvers()

    # Act
    res_kill = solve_greedy_max_kill(params)
    res_eff = solve_greedy_efficiency(params)

    # Assert
    for res in (res_kill, res_eff):
        assert res["max_kill"] == pytest.approx(30.0, abs=EPS)
        assert res["dose_indices"] == [2, 0, 1]
        assert res["schedule_gy"] == [2.0, 0.0, 1.0]
        _assert_schedule_invariants(params, res)


def test_backtracking_reconstructs_verified_mock_dp_tables():
    # Arrange
    params = get_benchmark_params()
    expected = get_mock_dp_result()

    # Act
    result = reconstruct_schedule(params, expected["dp_table"], expected["choice_table"])

    # Assert
    assert result["max_kill"] == pytest.approx(33.0, abs=EPS)
    assert result["dose_indices"] == [1, 1, 1]
    assert result["schedule_gy"] == [1.0, 1.0, 1.0]
    _assert_schedule_invariants(params, result)


def test_dp_benchmark_matches_verified_tables_and_schedule():
    # Arrange
    params = get_benchmark_params()
    expected = get_mock_dp_result()

    # Act
    dp_table, choice_table = compute_dp_tables(params)
    result = reconstruct_schedule(params, dp_table, choice_table)

    # Assert tables cell-for-cell (Rules 1, 2, 3)
    assert len(dp_table) == len(expected["dp_table"])
    for row_actual, row_expected in zip(dp_table, expected["dp_table"]):
        assert row_actual == pytest.approx(row_expected, abs=EPS)

    assert choice_table == expected["choice_table"]
    assert all(isinstance(k, int) for row in choice_table for k in row)

    # Assert reconstructed schedule
    assert result["max_kill"] == pytest.approx(33.0, abs=EPS)
    assert result["dose_indices"] == [1, 1, 1]
    assert result["schedule_gy"] == [1.0, 1.0, 1.0]
    _assert_schedule_invariants(params, result)


# ---------------------------------------------------------------------------
# 2. Clinical Presets & Safety Invariants Tests
# ---------------------------------------------------------------------------


def test_clinical_presets_cover_required_cases_and_validate():
    # Act
    presets = get_clinical_presets()

    # Assert
    assert len(presets) >= 4
    for name, params in presets.items():
        assert isinstance(name, str) and name.strip()
        assert isinstance(params["case_name"], str) and params["case_name"].strip()
        validate_params(params)

    values = list(presets.values())
    assert any(p["T"] == 3 and p["M_max"] == 5 and p["R"] == 2 for p in values)
    assert any(p["T"] == 15 for p in values)
    assert any(p["R"] == 0 for p in values)
    assert any("pediatric" in p["case_name"].lower() for p in values)

    # Fresh copy isolation check
    first_key = next(iter(presets))
    presets[first_key]["T"] = 999
    assert get_clinical_presets()[first_key]["T"] != 999


def test_zero_recovery_preset_matches_hand_derived_brute_force():
    # Arrange: T=5, M_max=11, R=0, tox=[0,2,5,9,14], kill=[0.0,1.1,2.4,3.9,5.6]
    # Optimal uses 1x 2.0 Gy (tox 5, kill 2.4) + 3x 1.0 Gy (tox 6, kill 3.3) + 1 rest = 5.7
    presets = get_clinical_presets()
    zero_rec = next(p for p in presets.values() if p["R"] == 0)

    # Act
    result = solve_brute_force(zero_rec)

    # Assert
    assert result["max_kill"] == pytest.approx(5.7, abs=EPS)
    assert result["dose_indices"] == [0, 1, 1, 1, 2]
    assert result["post_tox"][-1] == 11
    _assert_schedule_invariants(zero_rec, result)


@pytest.mark.parametrize("preset_name", list(get_clinical_presets().keys()))
def test_greedy_is_safe_on_clinical_preset(preset_name: str):
    # Arrange
    params = get_clinical_presets()[preset_name]
    solve_greedy_max_kill, solve_greedy_efficiency = _load_greedy_solvers()

    # Act
    res_kill = solve_greedy_max_kill(params)
    res_eff = solve_greedy_efficiency(params)

    # Assert
    _assert_schedule_invariants(params, res_kill)
    _assert_schedule_invariants(params, res_eff)


@pytest.mark.parametrize("preset_name", list(get_clinical_presets().keys()))
def test_dp_satisfies_invariants_on_clinical_preset(preset_name: str):
    # Arrange
    params = get_clinical_presets()[preset_name]

    # Act
    dp_result = _solve_dp(params)

    # Assert
    _assert_schedule_invariants(params, dp_result)


@pytest.mark.parametrize("preset_name", list(get_clinical_presets().keys()))
def test_dp_beats_or_ties_greedy_on_clinical_preset(preset_name: str):
    # Arrange
    params = get_clinical_presets()[preset_name]

    # Act
    dp_result = _solve_dp(params)
    solve_greedy_max_kill, solve_greedy_efficiency = _load_greedy_solvers()
    res_kill = solve_greedy_max_kill(params)
    res_eff = solve_greedy_efficiency(params)

    # Assert
    assert dp_result["max_kill"] >= res_kill["max_kill"] - EPS
    assert dp_result["max_kill"] >= res_eff["max_kill"] - EPS


# ---------------------------------------------------------------------------
# 3. Hand-Derived Edge Cases (Rules 2 & 3)
# ---------------------------------------------------------------------------

_EDGE_CASES = [
    pytest.param(
        {
            "case_name": "Single Session (T=1)",
            "T": 1,
            "M_max": 5,
            "R": 2,
            "s0": 0,
            "doses": [0.0, 1.0, 2.0],
            "tox": [0, 3, 5],
            "kill": [0.0, 11.0, 19.0],
        },
        19.0,
        [2],
        id="single_session_T1",
    ),
    pytest.param(
        {
            "case_name": "Zero Toxicity Budget (M_max=0)",
            "T": 4,
            "M_max": 0,
            "R": 2,
            "s0": 0,
            "doses": [0.0, 1.0, 2.0],
            "tox": [0, 2, 5],
            "kill": [0.0, 10.0, 18.0],
        },
        0.0,
        [0, 0, 0, 0],
        id="zero_budget_Mmax0",
    ),
    pytest.param(
        # Rule 2 check: on Day 0 (s0=4=M_max), tox=2 would give 4+2=6 > 4 even though
        # 4+2-2=4 <= 4 after recovery; Day 0 MUST rest, then Days 1-2 take k=1 twice -> 10.0.
        {
            "case_name": "Start at Ceiling (s0=M_max)",
            "T": 3,
            "M_max": 4,
            "R": 2,
            "s0": 4,
            "doses": [0.0, 1.0, 2.0],
            "tox": [0, 2, 4],
            "kill": [0.0, 5.0, 9.0],
        },
        10.0,
        [0, 1, 1],
        id="start_at_ceiling_s0_eq_Mmax",
    ),
    pytest.param(
        {
            "case_name": "Zero Recovery (R=0)",
            "T": 3,
            "M_max": 5,
            "R": 0,
            "s0": 0,
            "doses": [0.0, 1.0, 2.0],
            "tox": [0, 2, 5],
            "kill": [0.0, 6.0, 11.0],
        },
        12.0,
        [0, 1, 1],
        id="zero_recovery_R0",
    ),
    pytest.param(
        {
            "case_name": "Full Overnight Recovery (R>=M_max)",
            "T": 4,
            "M_max": 6,
            "R": 6,
            "s0": 0,
            "doses": [0.0, 1.0, 2.0, 3.0],
            "tox": [0, 2, 5, 8],
            "kill": [0.0, 4.0, 9.0, 15.0],
        },
        36.0,
        [2, 2, 2, 2],
        id="full_recovery_R_ge_Mmax",
    ),
    pytest.param(
        # Rule 3 (ALARA): k=1 (10.0), k=2 (10.0), k=3 (10.0 + 0.5*EPS) tie within EPS;
        # lower dose index k=1 must be kept.
        {
            "case_name": "ALARA Tie-Breaking Within EPS",
            "T": 1,
            "M_max": 5,
            "R": 2,
            "s0": 0,
            "doses": [0.0, 1.0, 2.0, 3.0],
            "tox": [0, 2, 4, 5],
            "kill": [0.0, 10.0, 10.0, 10.0 + 0.5 * EPS],
        },
        10.0,
        [1],
        id="alara_tie_break_within_eps",
    ),
]


@pytest.mark.parametrize("params, expected_kill, expected_indices", _EDGE_CASES)
def test_brute_force_edge_cases(
    params: dict[str, Any], expected_kill: float, expected_indices: list[int]
):
    # Act
    result = solve_brute_force(params)

    # Assert
    assert result["max_kill"] == pytest.approx(expected_kill, abs=EPS)
    assert result["dose_indices"] == expected_indices
    _assert_schedule_invariants(params, result)


@pytest.mark.parametrize("params, expected_kill, expected_indices", _EDGE_CASES)
def test_dp_edge_cases(
    params: dict[str, Any], expected_kill: float, expected_indices: list[int]
):
    # Act
    result = _solve_dp(params)

    # Assert
    assert result["max_kill"] == pytest.approx(expected_kill, abs=EPS)
    assert result["dose_indices"] == expected_indices
    _assert_schedule_invariants(params, result)


# ---------------------------------------------------------------------------
# 4. Input Validation (ValueError) Tests
# ---------------------------------------------------------------------------

_INVALID_PARAM_OVERRIDES = [
    pytest.param({"T": 0}, id="T_zero"),
    pytest.param({"T": -3}, id="T_negative"),
    pytest.param({"T": 2.5}, id="T_non_int"),
    pytest.param({"M_max": -1}, id="M_max_negative"),
    pytest.param({"M_max": 5.5}, id="M_max_non_int"),
    pytest.param({"R": -1}, id="R_negative"),
    pytest.param({"R": 1.5}, id="R_non_int"),
    pytest.param({"s0": -1}, id="s0_negative"),
    pytest.param({"s0": 6}, id="s0_exceeds_M_max"),
    pytest.param({"s0": 1.0}, id="s0_non_int"),
    pytest.param({"doses": [], "tox": [], "kill": []}, id="empty_dose_lists"),
    pytest.param({"tox": [0, 3]}, id="mismatched_tox_length"),
    pytest.param({"kill": [0.0, 11.0, 19.0, 25.0]}, id="mismatched_kill_length"),
    pytest.param({"doses": [0.5, 1.0, 2.0]}, id="option0_nonzero_dose"),
    pytest.param({"tox": [1, 3, 5]}, id="option0_nonzero_tox"),
    pytest.param({"kill": [1.0, 11.0, 19.0]}, id="option0_nonzero_kill"),
    pytest.param({"doses": [0.0, -1.0, 2.0]}, id="negative_dose"),
    pytest.param({"tox": [0, -3, 5]}, id="negative_tox"),
    pytest.param({"kill": [0.0, 11.0, -19.0]}, id="negative_kill"),
    pytest.param({"tox": [0, 3.5, 5]}, id="non_int_tox"),
]


@pytest.mark.parametrize("override", _INVALID_PARAM_OVERRIDES)
def test_validate_params_rejects_invalid_inputs(override: dict[str, Any]):
    # Arrange
    params = get_benchmark_params()
    params.update(override)

    # Act & Assert
    with pytest.raises(ValueError):
        validate_params(params)


def test_brute_force_rejects_invalid_params():
    # Arrange
    params = get_benchmark_params()
    params["T"] = 0

    # Act & Assert
    with pytest.raises(ValueError):
        solve_brute_force(params)


def test_dp_solver_rejects_invalid_params():
    # Arrange
    params = get_benchmark_params()
    params["T"] = 0

    # Act & Assert
    with pytest.raises(ValueError):
        compute_dp_tables(params)


# ---------------------------------------------------------------------------
# 5. Randomized Brute-Force Stress Tests (50 cases, seed=42, T <= 6)
# ---------------------------------------------------------------------------


def test_brute_force_50_random_cases_satisfy_invariants():
    # Arrange
    cases = _make_random_cases(count=50, seed=42)

    # Act & Assert
    for params in cases:
        validate_params(params)
        result = solve_brute_force(params)
        _assert_schedule_invariants(params, result)


def test_dp_matches_brute_force_on_50_random_cases():
    # Arrange
    cases = _make_random_cases(count=50, seed=42)

    # Act & Assert
    for params in cases:
        oracle = solve_brute_force(params)
        dp_result = _solve_dp(params)

        assert dp_result["max_kill"] == pytest.approx(oracle["max_kill"], abs=EPS)
        _assert_schedule_invariants(params, dp_result)

        solve_greedy_max_kill, solve_greedy_efficiency = _load_greedy_solvers()
        assert dp_result["max_kill"] >= solve_greedy_max_kill(params)["max_kill"] - EPS
        assert dp_result["max_kill"] >= solve_greedy_efficiency(params)["max_kill"] - EPS
