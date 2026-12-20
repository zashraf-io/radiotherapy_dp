"""Automated clinical, edge-case, and brute-force stress tests (pytest).

Role 5: Verify DP optimality against brute force (T <= 6) and check edge/error cases.
"""

import random

import pytest
from matplotlib.figure import Figure

from core.constants import EPS
from core.contract import (
    compute_next_toxicity,
    get_benchmark_params,
    get_mock_dp_result,
    is_dose_feasible,
    validate_params,
)
from core.greedy_baselines import solve_greedy_efficiency, solve_greedy_max_kill
from tests.clinical_presets import get_clinical_presets
from ui.schedule_chart import plot_clinical_schedule


def solve_brute_force(params):
    """Exhaustive recursive O(|D|^T) solver for small T <= 6."""
    validate_params(params)
    T = params["T"]
    if T > 6:
        raise ValueError("solve_brute_force only supports T <= 6.")

    M_max = params["M_max"]
    R = params["R"]
    doses = params["doses"]
    tox = params["tox"]
    kill = params["kill"]

    def search(day, s):
        if day == T:
            return 0.0, []

        best_kill = -1.0
        best_path = []
        for k in range(len(doses)):
            if not is_dose_feasible(s, tox[k], M_max):
                continue
            next_s = compute_next_toxicity(s, tox[k], R)
            rem_kill, rem_path = search(day + 1, next_s)
            total = kill[k] + rem_kill

            # Keep lower dose index on ties (ALARA)
            if total > best_kill + EPS:
                best_kill = total
                best_path = [k] + rem_path

        return best_kill, best_path

    max_kill, dose_indices = search(0, params["s0"])

    # Replay chosen indices to record toxicity values
    s = params["s0"]
    pre_tox = []
    peak_tox = []
    post_tox = []
    schedule_gy = []
    trace_steps = []

    for day, k in enumerate(dose_indices):
        pk = s + tox[k]
        nxt = compute_next_toxicity(s, tox[k], R)
        pre_tox.append(s)
        peak_tox.append(pk)
        post_tox.append(nxt)
        schedule_gy.append(doses[k])
        trace_steps.append(
            f"Session {day + 1} (t={day}): s={s} -> idx={k} ({doses[k]:.1f} Gy) -> peak={pk} -> next={nxt}"
        )
        s = nxt

    return {
        "method_name": "Brute Force",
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


def _run_dp(params):
    """Run live Role 2 + Role 3 DP pipeline; skip if not implemented yet."""
    try:
        from core.backtracking import reconstruct_schedule
        from core.dp_solver import compute_dp_tables

        dp_table, choice_table = compute_dp_tables(params)
        return reconstruct_schedule(params, dp_table, choice_table)
    except NotImplementedError:
        pytest.skip("Member 2/3 DP solver not implemented yet.")


def test_benchmark_greedy_and_mock_dp():
    bench = get_benchmark_params()
    mock_dp = get_mock_dp_result()
    gr_kill = solve_greedy_max_kill(bench)
    gr_eff = solve_greedy_efficiency(bench)

    assert mock_dp["max_kill"] == pytest.approx(33.0)
    assert gr_kill["max_kill"] == pytest.approx(30.0)
    assert gr_eff["max_kill"] == pytest.approx(30.0)


def test_benchmark_live_dp():
    bench = get_benchmark_params()
    mock_dp = get_mock_dp_result()
    res = _run_dp(bench)

    assert res["max_kill"] == pytest.approx(33.0)
    assert res["schedule_gy"] == [1.0, 1.0, 1.0]
    assert res["dp_table"] == mock_dp["dp_table"]


def test_brute_force_benchmark():
    bench = get_benchmark_params()
    bf = solve_brute_force(bench)

    assert bf["max_kill"] == pytest.approx(33.0)
    assert bf["schedule_gy"] == [1.0, 1.0, 1.0]


def test_clinical_presets_valid_and_greedy_feasible():
    presets = get_clinical_presets()
    assert len(presets) >= 4

    for name, params in presets.items():
        validate_params(params)
        gr = solve_greedy_max_kill(params)
        assert len(gr["schedule_gy"]) == params["T"], name
        for pk in gr["peak_tox"]:
            assert pk <= params["M_max"], name


def test_clinical_presets_dp_vs_greedy():
    presets = get_clinical_presets()
    for name, params in presets.items():
        dp_res = _run_dp(params)
        gr_kill = solve_greedy_max_kill(params)
        gr_eff = solve_greedy_efficiency(params)

        assert all(pk <= params["M_max"] for pk in dp_res["peak_tox"]), name
        assert dp_res["max_kill"] >= gr_kill["max_kill"] - EPS, name
        assert dp_res["max_kill"] >= gr_eff["max_kill"] - EPS, name


def _get_edge_cases():
    base_doses = [0.0, 1.0, 2.0]
    base_tox = [0, 2, 4]
    base_kill = [0.0, 10.0, 18.0]
    return [
        # M_max == 0: must rest every day
        {"case_name": "M_max=0", "T": 4, "M_max": 0, "R": 1, "s0": 0, "doses": base_doses, "tox": base_tox, "kill": base_kill},
        # s0 == M_max: starts at toxicity limit
        {"case_name": "s0=M_max", "T": 4, "M_max": 4, "R": 2, "s0": 4, "doses": base_doses, "tox": base_tox, "kill": base_kill},
        # R == 0: no recovery
        {"case_name": "R=0", "T": 4, "M_max": 4, "R": 0, "s0": 0, "doses": base_doses, "tox": base_tox, "kill": base_kill},
        # R >= max(tox): full recovery every night
        {"case_name": "R>=max_tox", "T": 4, "M_max": 4, "R": 10, "s0": 0, "doses": base_doses, "tox": base_tox, "kill": base_kill},
    ]


def test_edge_cases_brute_force_and_greedy():
    cases = _get_edge_cases()
    for p in cases:
        bf = solve_brute_force(p)
        gr = solve_greedy_max_kill(p)
        assert all(pk <= p["M_max"] for pk in bf["peak_tox"])
        assert bf["max_kill"] >= gr["max_kill"] - EPS

    # M_max == 0 must give zero kill
    assert solve_brute_force(cases[0])["max_kill"] == pytest.approx(0.0)
    # R >= max(tox) allows highest dose every day: 4 * 18.0 = 72.0
    assert solve_brute_force(cases[3])["max_kill"] == pytest.approx(72.0)


def test_edge_cases_live_dp():
    for p in _get_edge_cases():
        bf = solve_brute_force(p)
        dp_res = _run_dp(p)
        assert dp_res["max_kill"] == pytest.approx(bf["max_kill"])


@pytest.mark.parametrize(
    "bad_override",
    [
        {"T": 0},
        {"T": -2},
        {"M_max": -1},
        {"R": -1},
        {"s0": 6},
        {"doses": [1.0, 2.0], "tox": [0, 3], "kill": [0.0, 10.0]},
        {"doses": [0.0, 1.0], "tox": [0, 2, 3], "kill": [0.0, 5.0]},
        {"doses": [0.0, 1.0], "tox": [0, 2], "kill": [0.0, -5.0]},
    ],
)
def test_invalid_params_raise_value_error(bad_override):
    params = get_benchmark_params()
    params.update(bad_override)
    with pytest.raises(ValueError):
        validate_params(params)


def test_50_random_cases_match_brute_force():
    rng = random.Random(42)
    for idx in range(50):
        T = rng.randint(1, 5)
        M_max = rng.randint(0, 10)
        R = rng.randint(0, 6)
        s0 = rng.randint(0, M_max)
        num_doses = rng.randint(2, 4)

        doses = [0.0] + [float(i) for i in range(1, num_doses)]
        tox = [0] + [rng.randint(1, 5) for _ in range(1, num_doses)]
        kill = [0.0] + [round(rng.uniform(1.0, 20.0), 2) for _ in range(1, num_doses)]

        params = {
            "case_name": f"Random_{idx}",
            "T": T,
            "M_max": M_max,
            "R": R,
            "s0": s0,
            "doses": doses,
            "tox": tox,
            "kill": kill,
        }
        bf = solve_brute_force(params)
        dp_res = _run_dp(params)
        assert dp_res["max_kill"] == pytest.approx(bf["max_kill"], abs=1e-6)


def test_schedule_chart_returns_figure():
    bench = get_benchmark_params()
    dp_mock = get_mock_dp_result()
    gr = solve_greedy_max_kill(bench)
    fig = plot_clinical_schedule(bench, dp_mock, gr)
    assert isinstance(fig, Figure)
