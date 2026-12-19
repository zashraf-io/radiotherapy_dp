"""Shared constants and defaults for the Radiotherapy DP project.

Pre-built foundation file. Import these constants instead of hardcoding values.
"""

# Project info
APP_TITLE = "Radiotherapy Fractionation & OAR Toxicity DP Planner"
COURSE_CODE = "SBEG 207 — Introduction to Algorithms"
SUBMISSION_DEADLINE = "2026-12-22 23:59"

# Tie-breaking margin (ties keep the lower dose index / ALARA principle)
EPS = 1e-9

# Linear-Quadratic (LQ) radiobiology defaults
DEFAULT_TUMOR_ALPHA_BETA_GY = 10.0  # Tumor alpha/beta ratio (Gy)
DEFAULT_OAR_ALPHA_BETA_GY = 3.0     # Healthy Organ-at-Risk alpha/beta ratio (Gy)
DEFAULT_TOXICITY_SCALE = 1.5        # Maps OAR BED to integer toxicity units
STANDARD_DOSE_GRID_GY = [0.0, 1.0, 2.0, 3.0, 4.0]

# Canonical 3-day benchmark (proves both Greedy heuristics give 30.0 vs. DP 33.0)
BENCHMARK_3DAY_PARAMS = {
    "case_name": "3-Day Slide Benchmark (Greedy Counterexample)",
    "T": 3,
    "M_max": 5,
    "R": 2,
    "s0": 0,
    "doses": [0.0, 1.0, 2.0],
    "tox": [0, 3, 5],
    "kill": [0.0, 11.0, 19.0],
}

# Shared color palette for PySide6 GUI and Matplotlib charts
PALETTE = {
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
