"""Linear-Quadratic (LQ) radiobiology dose-response helper.

Role 1 (Implemented): Converts discrete radiation doses (in Gy) into:
  1) Integer OAR acute toxicity values
  2) Float tumor cell kill values
"""

from core.constants import (
    DEFAULT_OAR_ALPHA_BETA_GY,
    DEFAULT_TOXICITY_SCALE,
    DEFAULT_TUMOR_ALPHA_BETA_GY,
    STANDARD_DOSE_GRID_GY,
)


def build_lq_dose_tables(
    doses_gy,
    tumor_alpha_beta=DEFAULT_TUMOR_ALPHA_BETA_GY,
    oar_alpha_beta=DEFAULT_OAR_ALPHA_BETA_GY,
    tox_scale=DEFAULT_TOXICITY_SCALE,
):
    """Build OAR toxicity and tumor kill lists for a list of doses in Gy."""
    if tumor_alpha_beta <= 0 or oar_alpha_beta <= 0 or tox_scale <= 0:
        raise ValueError("tumor_alpha_beta, oar_alpha_beta, and tox_scale must be > 0.")

    if len(doses_gy) == 0 or doses_gy[0] != 0.0:
        raise ValueError("doses_gy must be non-empty and start with 0.0 (rest day).")

    tox_list = []
    kill_list = []

    for dose in doses_gy:
        if dose < 0:
            raise ValueError(f"Dose cannot be negative (got {dose}).")

        # Rest day gives zero toxicity and zero tumor kill
        if dose == 0.0:
            tox_list.append(0)
            kill_list.append(0.0)
        else:
            # Linear-Quadratic (LQ) Biologically Effective Dose formulas
            tumor_kill = dose * (1.0 + dose / tumor_alpha_beta)
            raw_tox = tox_scale * dose * (1.0 + dose / oar_alpha_beta)

            # Clamp positive doses to at least 1 toxicity unit (no free radiation)
            oar_tox = max(1, int(round(raw_tox)))

            tox_list.append(oar_tox)
            kill_list.append(tumor_kill)

    return tox_list, kill_list


if __name__ == "__main__":
    tox, kill = build_lq_dose_tables(STANDARD_DOSE_GRID_GY)
    print("Doses (Gy):", STANDARD_DOSE_GRID_GY)
    print("OAR Tox:   ", tox)
    print("Tumor Kill:", [round(x, 3) for x in kill])
