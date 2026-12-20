"""Annotated 2D DP table heatmap with backtracked path arrows.

Role 3: Return a Matplotlib Figure (do NOT call plt.show()).

Contract
--------
- params  : dict with keys T, M_max, R, s0, doses, tox, kill  (see core/contract.py)
- result  : dict with keys dp_table, choice_table, schedule, trace_steps,
            total_kill, ...  (planner output).  Fallbacks: result['dp'],
            result['choice'], params['dp_table'], params['choice_table'].

Returns
-------
matplotlib.figure.Figure
    A fully rendered figure (heatmap + cell annotations + backtracking
    arrows + start/end markers + schedule footer).  Caller owns the figure
    and should call plt.close(fig) after embedding/saving.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

try:
    from core.constants import PALETTE
except Exception:  # pragma: no cover - allows import in isolation
    PALETTE = {}


# --------------------------------------------------------------------------- #
#  Palette helper  (graceful when PALETTE has unexpected shape)
# --------------------------------------------------------------------------- #
def _p(*keys: str, default: Any) -> Any:
    """Fetch the first available key from PALETTE (dict or attr), else default."""
    for k in keys:
        if isinstance(PALETTE, dict) and k in PALETTE:
            return PALETTE[k]
        if hasattr(PALETTE, k):
            return getattr(PALETTE, k)
    return default


# --------------------------------------------------------------------------- #
#  Internal: extract the optimal (t, s) path
# --------------------------------------------------------------------------- #
def _optimal_path(
    params: Dict[str, Any],
    result: Dict[str, Any],
) -> List[Tuple[int, int]]:
    """
    Return the list of (t, s) cells visited by the optimal schedule, from
    (0, s0) through to (T, s_T).  Uses choice_table if present, otherwise
    falls back to trace_steps.
    """
    T = int(params["T"])
    R = int(params["R"])
    s0 = int(params["s0"])
    tox_list = params["tox"]

    choice_table = (
        result.get("choice_table")
        or result.get("choice")
        or params.get("choice_table")
    )

    path: List[Tuple[int, int]] = [(0, s0)]
    s = s0

    if choice_table is not None:
        for t in range(T):
            try:
                k = int(choice_table[t][s])
            except (IndexError, TypeError):
                break
            tox_added = int(tox_list[k])
            s_next = max(0, s + tox_added - R)
            path.append((t + 1, s_next))
            s = s_next
    else:
        # Last-ditch fallback: reconstruct from trace_steps if present.
        for step in result.get("trace_steps", []):
            t = int(step.get("t", len(path) - 1))
            k = int(step.get("k", 0))
            tox_added = int(tox_list[k])
            s_next = max(0, s + tox_added - R)
            path.append((t + 1, s_next))
            s = s_next

    return path


# --------------------------------------------------------------------------- #
#  Public: plot_dp_heatmap
# --------------------------------------------------------------------------- #
def plot_dp_heatmap(params, result):
    """Plot result['dp_table'] as an annotated heatmap with arrows along the optimal path."""
    # --- locate dp_table (accept multiple naming conventions) ---------------
    dp_table = (
        result.get("dp_table")
        or result.get("dp")
        or params.get("dp_table")
    )
    if dp_table is None:
        raise ValueError(
            "plot_dp_heatmap: 'dp_table' not found in result or params"
        )

    choice_table = (
        result.get("choice_table")
        or result.get("choice")
        or params.get("choice_table")
    )

    T = int(params["T"])
    M_max = int(params["M_max"])
    R = int(params["R"])
    s0 = int(params["s0"])
    doses = params.get("doses", [])
    K = len(doses) if doses else 0

    # --- build numeric matrix (NaN for unreachable) -------------------------
    arr = np.array(
        [
            [
                np.nan if (v is None or v == float("-inf") or float(v) != float(v))
                else float(v)
                for v in row
            ]
            for row in dp_table
        ],
        dtype=float,
    )
    rows, cols = arr.shape

    if rows != T + 1 or cols != M_max + 1:
        raise ValueError(
            f"dp_table shape {arr.shape} does not match expected "
            f"(T+1={T + 1}, M_max+1={M_max + 1})"
        )

    # --- colors --------------------------------------------------------------
    primary = _p("primary", "navy", "ieeenavy", default="#14365d")
    accent = _p("accent", "sky", "todoborder", default="#3186ff")
    bg = _p("bg", "background", "figbg", default="#f8fafc")
    text = _p("text", "mutedtext", "muted", default="#5a6473")
    danger = _p("danger", "arrow", "red", default="#d62728")
    success = _p("success", "green", "lime", default="#2ca02c")
    edge = _p("edge", "grid", default="#c9d3e0")
    unreachable_bg = _p("unreachable", "empty", default="#e6eaf2")

    # --- figure --------------------------------------------------------------
    fig_w = max(6.2, (cols + 1) * 0.95)
    fig_h = max(4.2, (rows + 1) * 0.85)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad(color=unreachable_bg)

    vmin = np.nanmin(arr)
    vmax = np.nanmax(arr)
    if not np.isfinite(vmin):
        vmin = 0.0
    if not np.isfinite(vmax) or vmax <= vmin:
        vmax = vmin + 1.0

    im = ax.imshow(
        arr,
        origin="lower",
        cmap=cmap,
        aspect="auto",
        norm=Normalize(vmin=vmin, vmax=vmax),
        interpolation="nearest",
    )
    cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cbar.set_label("Remaining tumor kill  (DP[t][s])", color=text, fontsize=9)
    cbar.ax.tick_params(labelsize=8, colors=text)

    # --- cell annotations (value + choice k) --------------------------------
    mid = (vmin + vmax) / 2.0
    for t in range(rows):
        for s in range(cols):
            v = arr[t, s]
            if np.isnan(v):
                ax.text(s, t, "—", ha="center", va="center",
                        color=text, fontsize=9, alpha=0.65)
                continue

            k_str = ""
            if choice_table is not None and t < len(choice_table):
                try:
                    k_val = int(choice_table[t][s])
                    k_str = f"\nk={k_val}"
                except Exception:
                    pass

            label = f"{v:.1f}{k_str}"
            txt_color = "white" if v < mid else "black"
            ax.text(s, t, label, ha="center", va="center",
                    color=txt_color, fontsize=8.5, fontweight="medium")

    # --- arrows along the optimal path ---------------------------------------
    path = _optimal_path(params, result)
    for i in range(len(path) - 1):
        t1, s1 = path[i]
        t2, s2 = path[i + 1]
        if not (0 <= t1 < rows and 0 <= s1 < cols
                and 0 <= t2 < rows and 0 <= s2 < cols):
            continue
        ax.annotate(
            "",
            xy=(s2, t2),
            xytext=(s1, t1),
            arrowprops=dict(
                arrowstyle="-|>",
                color=danger,
                lw=2.4,
                shrinkA=14,
                shrinkB=14,
                mutation_scale=15,
            ),
            zorder=5,
        )

    # --- highlight start/end cells ------------------------------------------
    if path:
        st, ss = path[0]
        et, es = path[-1]
        ax.scatter([ss], [st], s=260, facecolors="none",
                   edgecolors=danger, linewidths=2.4, zorder=6,
                   label=f"Start  (t={st}, s={ss})")
        ax.scatter([es], [et], s=260, facecolors="none",
                   edgecolors=success, linewidths=2.4, zorder=6,
                   label=f"End  (t={et}, s={es})")
        ax.legend(loc="upper right", fontsize=8, framealpha=0.92,
                  facecolor=bg, edgecolor=edge)

    # --- axes cosmetics ------------------------------------------------------
    ax.set_xticks(range(cols))
    ax.set_yticks(range(rows))
    ax.set_xticklabels([str(s) for s in range(cols)], color=text, fontsize=9)
    ax.set_yticklabels([f"t={t}" for t in range(rows)], color=text, fontsize=9)
    ax.set_xlabel("Pre-session OAR toxicity  s", color=text, fontsize=10)
    ax.set_ylabel("Session  t", color=text, fontsize=10)

    k_part = f", |D|={K}" if K else ""
    ax.set_title(
        f"Bottom-Up DP Table & Optimal Backtracking Path\n"
        f"(T={T}, M_max={M_max}, R={R}, s0={s0}{k_part})",
        fontsize=11, color=primary, fontweight="bold", pad=10,
    )

    # Subtle grid
    ax.set_xticks(np.arange(-0.5, cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, rows, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.6, alpha=0.7)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.tick_params(which="major", length=0)

    for spine in ax.spines.values():
        spine.set_color(edge)

    # --- footer summary ------------------------------------------------------
    total_kill = result.get("total_kill")
    schedule = result.get("schedule", [])
    if total_kill is not None and schedule:
        sched_str = ", ".join(f"{float(d):.1f}" for d in schedule)
        fig.text(
            0.5, 0.01,
            f"Optimal schedule: [{sched_str}] Gy   |   "
            f"Total kill = {float(total_kill):.2f}",
            ha="center", va="bottom", fontsize=9, color=text, style="italic",
        )
        plt.tight_layout(rect=(0, 0.045, 1, 1))
    else:
        plt.tight_layout()

    return fig
