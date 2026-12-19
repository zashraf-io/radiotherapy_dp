"""Curated clinical radiotherapy scenarios and boundary edge-case presets.

Assigned Owner: Member 5
"""

from src.contract import FractionationParams, get_benchmark_params


def get_clinical_presets() -> dict[str, FractionationParams]:
    """Return a dictionary of >= 4 named `FractionationParams` test scenarios.

    Must include at least:
    1. '1. Slide Benchmark (3-Day Counterexample)' -> `get_benchmark_params()`
    2. '2. Standard Head & Neck (Spinal Cord OAR, 15 Sessions)' -> LQ-derived clinical schedule
    3. '3. Pediatric Radiosensitive OAR (Tight M_max Ceiling)' -> Forces low-dose hyperfractionation
    4. '4. Impaired Repair / Zero Recovery (R = 0 Edge Case)' -> Reduces to static toxicity budget
    """
    # TODO (Member 5): Populate and return >= 4 realistic clinical and edge-case presets.
    return {"1. Slide Benchmark (3-Day Counterexample)": get_benchmark_params()}
