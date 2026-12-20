"""Curated clinical radiotherapy scenarios and boundary presets.

Role 5: Provides 4 validated plain-dict presets (3-day benchmark + 3 LQ clinical cases)
consumed by both the PySide6 GUI and the pytest verification suite.
"""

from core.contract import get_benchmark_params
from core.radiobiology import build_lq_dose_tables


def get_clinical_presets():
    """Return dict mapping scenario name -> params dict."""
    # TODO (Member 5): Add 15-session Spinal Cord OAR, Pediatric Tight M_max, and R=0 presets
    return {"1. Slide Benchmark (3-Day Counterexample)": get_benchmark_params()}
