"""Curated clinical radiotherapy scenarios and boundary presets.

Role 5: Return >= 4 named params dicts (benchmark + LQ clinical cases).
"""

from core.constants import STANDARD_DOSE_GRID_GY
from core.contract import get_benchmark_params
from core.radiobiology import build_lq_dose_tables


def get_clinical_presets():
    """Return dict mapping scenario name -> params dict."""
    # Preset 2: Spinal Cord OAR (15 sessions, low alpha/beta = 2.0)
    sc_doses = list(STANDARD_DOSE_GRID_GY)
    sc_tox, sc_kill = build_lq_dose_tables(
        sc_doses, tumor_alpha_beta=10.0, oar_alpha_beta=2.0, tox_scale=1.5
    )
    spinal_cord = {
        "case_name": "2. Spinal Cord OAR (15 Sessions, LQ)",
        "T": 15,
        "M_max": 12,
        "R": 4,
        "s0": 0,
        "doses": sc_doses,
        "tox": sc_tox,
        "kill": sc_kill,
    }

    # Preset 3: Pediatric tight M_max ceiling (10 sessions)
    ped_doses = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    ped_tox, ped_kill = build_lq_dose_tables(
        ped_doses, tumor_alpha_beta=10.0, oar_alpha_beta=3.0, tox_scale=2.0
    )
    pediatric = {
        "case_name": "3. Pediatric Tight Ceiling (10 Sessions, LQ)",
        "T": 10,
        "M_max": 7,
        "R": 2,
        "s0": 1,
        "doses": ped_doses,
        "tox": ped_tox,
        "kill": ped_kill,
    }

    # Preset 4: Zero overnight recovery (R = 0)
    r0_doses = [0.0, 1.0, 2.0, 3.0]
    r0_tox, r0_kill = build_lq_dose_tables(
        r0_doses, tumor_alpha_beta=10.0, oar_alpha_beta=3.0, tox_scale=1.5
    )
    zero_recovery = {
        "case_name": "4. Zero Recovery (R=0, 6 Sessions)",
        "T": 6,
        "M_max": 8,
        "R": 0,
        "s0": 0,
        "doses": r0_doses,
        "tox": r0_tox,
        "kill": r0_kill,
    }

    return {
        "1. Slide Benchmark (3-Day Counterexample)": get_benchmark_params(),
        spinal_cord["case_name"]: spinal_cord,
        pediatric["case_name"]: pediatric,
        zero_recovery["case_name"]: zero_recovery,
    }


if __name__ == "__main__":
    for name, p in get_clinical_presets().items():
        print(f"{name}: T={p['T']}, M_max={p['M_max']}, R={p['R']}, doses={p['doses']}")
