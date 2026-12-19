"""Discretized Linear-Quadratic (LQ) radiobiology dose-response curves.

Assigned Owner: Member 1
"""

from src.constants import (
    DEFAULT_OAR_ALPHA_BETA_GY,
    DEFAULT_TOXICITY_SCALE,
    DEFAULT_TUMOR_ALPHA_BETA_GY,
)


def build_lq_dose_tables(
    doses_gy: list[float],
    tumor_alpha_beta: float = DEFAULT_TUMOR_ALPHA_BETA_GY,
    oar_alpha_beta: float = DEFAULT_OAR_ALPHA_BETA_GY,
    tox_scale: float = DEFAULT_TOXICITY_SCALE,
) -> tuple[list[int], list[float]]:
    """Convert discrete radiation doses (Gy) into integer OAR toxicity and float tumor kill tables.

    Uses the clinical Biologically Effective Dose (BED) Linear-Quadratic relation:
        kill(d) = d * (1.0 + d / tumor_alpha_beta)
        tox(d)  = max(1, round(tox_scale * d * (1.0 + d / oar_alpha_beta)))   for d > 0
        tox(0)  = 0,  kill(0) = 0.0

    Note on `max(1, ...)`: Clamping any positive dose `d > 0` to `tox >= 1` prevents
    tiny fractional doses from rounding to zero toxicity ("free radiation").

    Args:
        doses_gy: Sorted non-negative dose levels in Gy, starting with `0.0`.
        tumor_alpha_beta: Tumor alpha/beta ratio in Gy (must be > 0).
        oar_alpha_beta: Healthy Organ-at-Risk alpha/beta ratio in Gy (must be > 0).
        tox_scale: Positive multiplier mapping continuous OAR BED to integer toxicity units.

    Returns:
        `(tox_list, kill_list)` aligned 1-to-1 with `doses_gy`.
    """
    # TODO (Member 1): Validate positive ratios/scale and non-negative doses starting at 0.0,
    # compute kill(d) and integer tox(d) with max(1, ...) for d > 0, and return (tox_list, kill_list).
    raise NotImplementedError("TODO (Member 1): Implement build_lq_dose_tables in src/radiobiology.py")
