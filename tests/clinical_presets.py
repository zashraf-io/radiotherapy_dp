"""Curated clinical radiotherapy scenarios and boundary presets.

Role 5: Provides 4 validated plain-dict presets (3-day benchmark + 3 LQ clinical cases)
consumed by both the PySide6 GUI and the pytest verification suite.
"""

from typing import Any

from core.constants import STANDARD_DOSE_GRID_GY
from core.contract import get_benchmark_params
from core.radiobiology import build_lq_dose_tables


def get_clinical_presets() -> dict[str, dict[str, Any]]:
    """Return a fresh dict mapping display name -> validated params dict."""
    # Standard LQ table (tumor alpha/beta = 10 Gy, late-responding OAR = 3 Gy):
    # doses = [0.0, 1.0, 2.0, 3.0, 4.0] -> tox = [0, 2, 5, 9, 14], kill = [0.0, 1.1, 2.4, 3.9, 5.6]
    std_doses = list(STANDARD_DOSE_GRID_GY)
    std_tox, std_kill = build_lq_dose_tables(std_doses)

    # Pediatric LQ table with finer dose steps and heightened OAR radiosensitivity
    # (oar_alpha_beta = 2.0 Gy, tox_scale = 2.0 -> tox = [0, 1, 3, 5, 8]).
    pediatric_doses = [0.0, 0.5, 1.0, 1.5, 2.0]
    pediatric_tox, pediatric_kill = build_lq_dose_tables(
        pediatric_doses,
        tumor_alpha_beta=10.0,
        oar_alpha_beta=2.0,
        tox_scale=2.0,
    )

    return {
        # 1. Canonical 3-day counterexample from core/constants.py (DP = 33.0 vs. Greedy = 30.0)
        "1. Slide Benchmark (3-Day Counterexample)": get_benchmark_params(),
        # 2. 3-week (15 weekday sessions) spinal cord OAR protocol: moderate overnight
        #    repair (R = 3) with a strict cord toxicity ceiling (M_max = 15) where
        #    large early fractions trap greedy while steady moderate fractions win.
        "2. Spinal Cord OAR (15-Day LQ Protocol)": {
            "case_name": "15-Day Spinal Cord OAR (LQ Model)",
            "T": 15,
            "M_max": 15,
            "R": 3,
            "s0": 0,
            "doses": list(std_doses),
            "tox": list(std_tox),
            "kill": list(std_kill),
        },
        # 3. 2-week pediatric protocol with sensitive OAR tissue and a tight toxicity
        #    ceiling (M_max = 8, R = 2), requiring cautious low-dose fractionation.
        "3. Pediatric Tight Ceiling (Low M_max)": {
            "case_name": "Pediatric Tight Ceiling (Low M_max)",
            "T": 10,
            "M_max": 8,
            "R": 2,
            "s0": 0,
            "doses": list(pediatric_doses),
            "tox": list(pediatric_tox),
            "kill": list(pediatric_kill),
        },
        # 4. Zero overnight recovery (R = 0): purely cumulative toxicity budget (M_max = 11)
        #    across 5 sessions, showing discrete budget allocation without tissue repair.
        "4. Zero-Recovery Cumulative Budget (R = 0)": {
            "case_name": "Zero-Recovery Cumulative OAR (R = 0)",
            "T": 5,
            "M_max": 11,
            "R": 0,
            "s0": 0,
            "doses": list(std_doses),
            "tox": list(std_tox),
            "kill": list(std_kill),
        },
    }
