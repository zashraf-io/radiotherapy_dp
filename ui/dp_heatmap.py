"""Visualize the DP table and the schedule reconstructed from its choices."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from matplotlib import colormaps
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from core.constants import PALETTE
from core.contract import compute_next_toxicity, is_dose_feasible, validate_params


def plot_dp_heatmap(params, result):
    """Return a Matplotlib Figure showing DP values, choices, and optimal path."""
    validate_params(params)

    T = params["T"]
    M_max = params["M_max"]
    R = params["R"]
    s0 = params["s0"]
    doses = params["doses"]
    toxicity = params["tox"]
    dp_table = result["dp_table"]
    choice_table = result["choice_table"]

    if len(dp_table) != T + 1 or any(len(row) != M_max + 1 for row in dp_table):
        raise ValueError(
            f"dp_table must have shape ({T + 1}, {M_max + 1})."
        )
    if len(choice_table) != T or any(
        len(row) != M_max + 1 for row in choice_table
    ):
        raise ValueError(
            f"choice_table must have shape ({T}, {M_max + 1})."
        )

    values = np.asarray(dp_table, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("dp_table must contain only finite numbers.")

    path = [(0, s0)]
    schedule = []
    state = s0
    for t in range(T):
        k = choice_table[t][state]
        if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < len(doses):
            raise ValueError(
                f"choice_table[{t}][{state}] must be a valid dose index."
            )
        if not is_dose_feasible(state, toxicity[k], M_max):
            raise ValueError(
                f"choice_table[{t}][{state}] selects an infeasible dose."
            )

        schedule.append(doses[k])
        state = compute_next_toxicity(state, toxicity[k], R)
        path.append((t + 1, state))

    rows, cols = values.shape
    vmin = float(values.min())
    vmax = float(values.max())
    if vmax <= vmin:
        vmax = vmin + 1.0

    fig_w = min(11.0, max(7.5, 0.95 * cols + 2.0))
    fig_h = min(7.5, max(5.2, 0.72 * rows + 2.0))
    fig = Figure(figsize=(fig_w, fig_h), dpi=100, facecolor=PALETTE["bg_light"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(PALETTE["bg_light"])

    cmap = colormaps["viridis"].copy()
    image = ax.imshow(
        values,
        origin="upper",
        aspect="auto",
        cmap=cmap,
        norm=Normalize(vmin=vmin, vmax=vmax),
        interpolation="nearest",
    )
    colorbar = fig.colorbar(image, ax=ax, fraction=0.045, pad=0.04)
    colorbar.set_label("Maximum remaining tumor kill", color=PALETTE["text_dark"])
    colorbar.ax.tick_params(colors=PALETTE["muted_gray"])

    midpoint = (vmin + vmax) / 2
    dense_grid = max(rows, cols) > 10
    if dense_grid:
        annotation_size = 6.0
    elif rows <= 10 and cols <= 8:
        annotation_size = 8.0
    else:
        annotation_size = 7.0
    for t in range(rows):
        for s in range(cols):
            label = f"{values[t, s]:.1f}"
            if t < T:
                k = choice_table[t][s]
                if (
                    isinstance(k, bool)
                    or not isinstance(k, int)
                    or not 0 <= k < len(doses)
                ):
                    raise ValueError(
                        f"choice_table[{t}][{s}] must be a valid dose index."
                    )
                label += f"\nk={k}" if dense_grid else f"\nk={k}, {doses[k]:g} Gy"

            ax.text(
                s,
                t,
                label,
                ha="center",
                va="center",
                fontsize=annotation_size,
                fontweight="normal",
                color="black" if values[t, s] > midpoint else "white",
            )

    for (t1, s1), (t2, s2) in zip(path, path[1:]):
        ax.annotate(
            "",
            xy=(s2, t2),
            xytext=(s1, t1),
            arrowprops={
                "arrowstyle": "-|>",
                "color": PALETTE["crimson_limit"],
                "linewidth": 2.2,
                "shrinkA": 14,
                "shrinkB": 14,
            },
            zorder=4,
        )

    for t, s in path:
        ax.add_patch(
            Rectangle(
                (s - 0.48, t - 0.48),
                0.96,
                0.96,
                fill=False,
                edgecolor=PALETTE["amber"],
                linewidth=2,
                zorder=5,
            )
        )
    ax.scatter(
        [path[0][1]],
        [path[0][0]],
        s=180,
        facecolors="none",
        edgecolors=PALETTE["emerald"],
        linewidths=2,
        label="Start",
        zorder=6,
    )
    ax.scatter(
        [path[-1][1]],
        [path[-1][0]],
        s=180,
        facecolors="none",
        edgecolors=PALETTE["sky_blue"],
        linewidths=2,
        label="End",
        zorder=6,
    )

    ax.set_xticks(range(cols))
    ax.set_yticks(range(rows))
    ax.set_xticklabels(range(cols))
    ax.set_yticklabels([f"t={t}" for t in range(rows)])
    ax.set_xlabel("Starting toxicity state (s)")
    ax.set_ylabel("Session (t)")
    ax.set_title(
        f"Bottom-Up DP Table and Optimal Path\n"
        f"{params.get('case_name', 'Radiotherapy case')} "
        f"(T={T}, M_max={M_max}, R={R}, s0={s0})",
        color=PALETTE["navy"],
        fontweight="bold",
        pad=28,
    )
    ax.set_xticks(np.arange(-0.5, cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, rows, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.tick_params(which="major", length=0)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=2,
        fontsize=8.5,
        frameon=True,
        facecolor="white",
        edgecolor=PALETTE["slate_grid"],
    )

    schedule_text = ", ".join(f"{dose:.1f}" for dose in schedule)
    footer_kill = float(result.get("max_kill", values[0, s0]))
    fig.text(
        0.5,
        0.045,
        f"Optimal schedule: [{schedule_text}] Gy"
        f"   |   Total kill: {footer_kill:.2f}",
        ha="center",
        color=PALETTE["text_dark"],
        fontsize=9 if len(schedule) > 8 else 10,
        fontweight="bold",
    )
    fig.text(
        0.5,
        0.015,
        "Cell labels show DP value and selected dose option; "
        "the outlined cells trace the optimal schedule.",
        ha="center",
        color=PALETTE["muted_gray"],
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.08, 1, 0.97))
    return fig


if __name__ == "__main__":
    from core.backtracking import reconstruct_schedule
    from core.contract import get_benchmark_params
    from core.dp_solver import compute_dp_tables

    benchmark = get_benchmark_params()
    dp_table, choice_table = compute_dp_tables(benchmark)
    solution = reconstruct_schedule(benchmark, dp_table, choice_table)
    figure = plot_dp_heatmap(benchmark, solution)
    out_path = Path("figures_out") / "dp_heatmap_demo.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(out_path, dpi=150)
    print(f"Saved DP heatmap demo to {out_path}")
