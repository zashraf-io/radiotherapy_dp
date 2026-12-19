"""Curated clinical radiotherapy scenarios and boundary presets.

Role 5: Return >= 4 named params dicts (including 3-day benchmark + LQ clinical cases).
"""

from core.contract import get_benchmark_params


def get_clinical_presets():
    """Return dict mapping scenario name -> params dict."""
    # TODO (Member 5): Add 15-session Spinal Cord OAR, Pediatric Tight M_max, and R=0 presets
    return {"1. Slide Benchmark (3-Day Counterexample)": get_benchmark_params()}
