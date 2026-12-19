"""Shared project-wide constants, radiobiological defaults, and benchmark fixtures.

Pre-built shared foundation file. Do NOT duplicate or hardcode these values
inside individual modules; import them from `src.constants`.
"""

from typing import Final

# Project & Window Metadata
APP_TITLE: Final[str] = "Radiotherapy Fractionation & OAR Toxicity DP Planner"
COURSE_CODE: Final[str] = "SBEG 207 — Introduction to Algorithms"
SUBMISSION_DEADLINE: Final[str] = "2026-12-22 23:59"

# Numerical & Algorithmic Guardrails
EPS: Final[float] = 1e-9  # Strict improvement margin (ties favor smaller dose index / ALARA)
MAX_HORIZON_SESSIONS: Final[int] = 60
MAX_TOXICITY_CEILING: Final[int] = 500
STRESS_TEST_MAX_T: Final[int] = 6

# Linear-Quadratic (LQ) Radiobiology Reference Defaults (Fowler BED Model)
DEFAULT_TUMOR_ALPHA_BETA_GY: Final[float] = 10.0  # Early-responding tumor tissue (Gy)
DEFAULT_OAR_ALPHA_BETA_GY: Final[float] = 3.0     # Late-responding Organ-at-Risk, e.g., spinal cord (Gy)
DEFAULT_TOXICITY_SCALE: Final[float] = 1.5        # Scaling factor mapping OAR BED -> integer toxicity units
STANDARD_DOSE_GRID_GY: Final[tuple[float, ...]] = (0.0, 1.0, 2.0, 3.0, 4.0)

# Canonical 3-Session Hand-Traced Benchmark (Proves Greedy Suboptimality: 30.0 vs. DP 33.0)
# Note: Dose level 2.0 Gy beats 1.0 Gy on BOTH raw kill (19 > 11) and kill/tox ratio (3.80 > 3.67),
# causing both Max-Kill Greedy and Max-Efficiency Greedy to choose [2.0, 0.0, 1.0] = 30.0,
# whereas Bottom-Up DP selects steady fractionation [1.0, 1.0, 1.0] = 33.0.
BENCHMARK_3DAY_CONFIG: Final[dict] = {
    "case_name": "3-Day Slide Benchmark (Greedy Counterexample)",
    "T": 3,
    "M_max": 5,
    "R": 2,
    "s0": 0,
    "doses": [0.0, 1.0, 2.0],
    "tox": [0, 3, 5],
    "kill": [0.0, 11.0, 19.0],
}

# Unified Calm Engineering Color Palette (PySide6 GUI & Matplotlib Figures)
PALETTE: Final[dict[str, str]] = {
    "navy": "#14365D",
    "sky_blue": "#3186FF",
    "emerald": "#1E8E5A",
    "amber": "#D97706",
    "crimson_limit": "#D93025",
    "slate_grid": "#E2E8F0",
    "bg_light": "#F8FAFC",
    "text_dark": "#0F172A",
    "muted_gray": "#64748B",
}
