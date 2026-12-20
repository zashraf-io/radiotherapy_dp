"""Clinical daily dose bars and OAR toxicity trajectory vs. safety ceiling.

Role 4: Return a Matplotlib Figure (do NOT call plt.show()).
"""

import numpy as np
from matplotlib.figure import Figure

from core.constants import PALETTE


def plot_clinical_schedule(params, dp_result, greedy_result=None):
    """Plot daily Gy bars (top) and peak/post toxicity vs. red M_max ceiling (bottom).

    Args:
        params: Plain dict matching core.contract schema.
        dp_result: Result dict for the DP optimal schedule.
        greedy_result: Optional result dict for a Greedy baseline comparison.

    Returns:
        matplotlib.figure.Figure ready to embed in FigureCanvasQTAgg or save to PNG.
    """
    t_days = int(params["T"])
    m_max = int(params["M_max"])
    case_name = params.get("case_name", "Radiotherapy Schedule")

    days = np.arange(1, t_days + 1)
    day_labels = [f"Day {d}" if t_days <= 10 else f"D{d}" for d in days]

    dp_doses = list(dp_result.get("schedule_gy", []))
    dp_peak = list(dp_result.get("peak_tox", []))
    dp_post = list(dp_result.get("post_tox", []))
    dp_kill = float(dp_result.get("max_kill", 0.0))

    has_greedy = greedy_result is not None and len(greedy_result.get("schedule_gy", [])) == t_days

    fig = Figure(figsize=(8.6, 6.0), dpi=100, facecolor="white")
    ax_dose, ax_tox = fig.subplots(
        2,
        1,
        sharex=True,
        gridspec_kw={"height_ratios": [1.0, 1.15], "hspace": 0.24},
    )

    # ------------------------------------------------------------------
    # Subtitle summary comparing DP vs Greedy (if provided)
    # ------------------------------------------------------------------
    if has_greedy:
        gr_kill = float(greedy_result.get("max_kill", 0.0))
        gain = dp_kill - gr_kill
        pct = (gain / gr_kill * 100.0) if gr_kill > 0 else 0.0
        subtitle = (
            f"DP Optimal Kill: {dp_kill:.1f}   |   "
            f"Greedy Kill: {gr_kill:.1f}   |   "
            f"Gain: {gain:+.1f} ({pct:+.1f}%)"
        )
    else:
        subtitle = f"DP Optimal Total Tumor Kill: {dp_kill:.1f}   |   M_max = {m_max}   |   R = {params.get('R', 0)}"

    fig.suptitle(
        f"Clinical Schedule — {case_name}",
        fontsize=12,
        fontweight="bold",
        color=PALETTE["navy"],
        y=0.965,
    )
    fig.text(
        0.5,
        0.915,
        subtitle,
        ha="center",
        va="center",
        fontsize=9,
        color=PALETTE["muted_gray"],
    )

    # ------------------------------------------------------------------
    # Top Subplot: Daily Radiation Dose (Gy)
    # ------------------------------------------------------------------
    ax_dose.set_facecolor(PALETTE["bg_light"])
    ax_dose.grid(axis="y", color=PALETTE["slate_grid"], linestyle="--", linewidth=0.8, zorder=0)

    if has_greedy:
        gr_doses = list(greedy_result.get("schedule_gy", []))
        bar_w = 0.36
        bars_dp = ax_dose.bar(
            days - bar_w / 2,
            dp_doses,
            width=bar_w,
            color=PALETTE["navy"],
            edgecolor="white",
            linewidth=0.6,
            label=f"DP Optimal ({dp_kill:.1f} kill)",
            zorder=3,
        )
        bars_gr = ax_dose.bar(
            days + bar_w / 2,
            gr_doses,
            width=bar_w,
            color=PALETTE["amber"],
            edgecolor="white",
            linewidth=0.6,
            label=f"{greedy_result.get('method_name', 'Greedy')} ({float(greedy_result.get('max_kill', 0.0)):.1f} kill)",
            zorder=3,
        )
        if t_days <= 16:
            for bar in bars_dp:
                h = bar.get_height()
                ax_dose.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + 0.06,
                    f"{h:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    fontweight="bold",
                    color=PALETTE["navy"],
                )
            for bar in bars_gr:
                h = bar.get_height()
                ax_dose.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + 0.06,
                    f"{h:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    color=PALETTE["amber"],
                )
    else:
        bar_w = 0.52
        bars_dp = ax_dose.bar(
            days,
            dp_doses,
            width=bar_w,
            color=PALETTE["navy"],
            edgecolor="white",
            linewidth=0.6,
            label=f"DP Optimal ({dp_kill:.1f} kill)",
            zorder=3,
        )
        if t_days <= 16:
            for bar in bars_dp:
                h = bar.get_height()
                ax_dose.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + 0.06,
                    f"{h:.1f} Gy",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    fontweight="bold",
                    color=PALETTE["navy"],
                )

    max_dose = max(
        [max(params.get("doses", [1.0]), default=1.0)]
        + dp_doses
        + (list(greedy_result.get("schedule_gy", [])) if has_greedy else [])
    )
    ax_dose.set_ylim(0, max(1.0, max_dose * 1.28))
    ax_dose.set_ylabel("Daily Dose (Gy)", fontsize=9.5, fontweight="bold", color=PALETTE["text_dark"])
    ax_dose.set_title("Daily Fractionated Dose Schedule", fontsize=10, fontweight="bold", color=PALETTE["text_dark"], loc="left", pad=6)
    ax_dose.legend(
        loc="lower right",
        bbox_to_anchor=(1.0, 1.02),
        ncol=2,
        frameon=False,
        fontsize=8.5,
    )
    ax_dose.spines["top"].set_visible(False)
    ax_dose.spines["right"].set_visible(False)
    ax_dose.spines["left"].set_color(PALETTE["slate_grid"])
    ax_dose.spines["bottom"].set_color(PALETTE["slate_grid"])

    # ------------------------------------------------------------------
    # Bottom Subplot: OAR Toxicity Trajectory vs. Safety Ceiling (M_max)
    # ------------------------------------------------------------------
    ax_tox.set_facecolor(PALETTE["bg_light"])
    ax_tox.grid(axis="y", color=PALETTE["slate_grid"], linestyle="--", linewidth=0.8, zorder=0)

    y_upper = max(m_max + 1.5, (max(dp_peak) if dp_peak else 0) + 1.5, 2.0)

    # Shaded danger zone above safety ceiling
    ax_tox.axhspan(m_max, y_upper, color=PALETTE["crimson_limit"], alpha=0.08, zorder=1)
    ax_tox.axhline(
        m_max,
        color=PALETTE["crimson_limit"],
        linestyle="--",
        linewidth=1.6,
        label=f"Safety Limit (M_max = {m_max})",
        zorder=2,
    )

    # DP Peak & Post-recovery toxicity
    ax_tox.plot(
        days,
        dp_peak,
        color=PALETTE["sky_blue"],
        linewidth=2.2,
        marker="o",
        markersize=7,
        markeredgecolor="white",
        markeredgewidth=0.9,
        label="DP Peak Toxicity (acute)",
        zorder=4,
    )
    ax_tox.plot(
        days,
        dp_post,
        color=PALETTE["emerald"],
        linewidth=1.9,
        linestyle="--",
        marker="s",
        markersize=5.5,
        markeredgecolor="white",
        markeredgewidth=0.8,
        label="DP Post-Recovery Toxicity",
        zorder=3,
    )

    if has_greedy:
        gr_peak = list(greedy_result.get("peak_tox", []))
        ax_tox.plot(
            days,
            gr_peak,
            color=PALETTE["amber"],
            linewidth=1.8,
            linestyle=":",
            marker="D",
            markersize=5.5,
            markeredgecolor="white",
            markeredgewidth=0.7,
            label="Greedy Peak Toxicity",
            zorder=3,
        )

    if t_days <= 15:
        for d, pk, ps in zip(days, dp_peak, dp_post):
            ax_tox.annotate(
                f"{pk}",
                (d, pk),
                textcoords="offset points",
                xytext=(0, 8),
                ha="center",
                fontsize=8,
                fontweight="bold",
                color=PALETTE["navy"],
            )
            ax_tox.annotate(
                f"{ps}",
                (d, ps),
                textcoords="offset points",
                xytext=(0, -13),
                ha="center",
                fontsize=7.5,
                color=PALETTE["emerald"],
            )

    ax_tox.set_ylim(-0.65, y_upper)
    if m_max <= 10:
        ax_tox.set_yticks(range(0, int(np.ceil(y_upper)) + 1))

    ax_tox.set_xticks(days)
    ax_tox.set_xticklabels(day_labels, fontsize=9, color=PALETTE["text_dark"])
    ax_tox.set_xlabel("Treatment Session", fontsize=9.5, fontweight="bold", color=PALETTE["text_dark"])
    ax_tox.set_ylabel("OAR Toxicity Units", fontsize=9.5, fontweight="bold", color=PALETTE["text_dark"])
    ax_tox.set_title("Organ-at-Risk (OAR) Acute Toxicity vs. Safety Ceiling", fontsize=10, fontweight="bold", color=PALETTE["text_dark"], loc="left", pad=6)
    ax_tox.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.27),
        frameon=True,
        facecolor="white",
        edgecolor=PALETTE["slate_grid"],
        fontsize=8,
        ncol=2,
    )
    ax_tox.spines["top"].set_visible(False)
    ax_tox.spines["right"].set_visible(False)
    ax_tox.spines["left"].set_color(PALETTE["slate_grid"])
    ax_tox.spines["bottom"].set_color(PALETTE["slate_grid"])

    fig.subplots_adjust(left=0.09, right=0.97, top=0.83, bottom=0.22)
    return fig
