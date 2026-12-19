"""Annotated 2D DP table heatmap with backtracked optimal state-transition arrows.

Assigned Owner: Member 3
"""

import matplotlib.figure
from src.contract import FractionationParams, FractionationResult


def plot_dp_table_heatmap(
    params: FractionationParams,
    result: FractionationResult,
) -> matplotlib.figure.Figure:
    """Render `result.dp_table` as an annotated 2D heatmap and overlay the backtracked path.

    Requirements:
    - Do NOT call `plt.show()` inside this function; create and return a `matplotlib.figure.Figure`
      so Member 4 can embed it into PySide6 (`FigureCanvasQTAgg`) and Member 6 can save high-DPI PNGs.
    - Annotate cells with `dp_table[t][s]` values (and chosen dose Gy when table size <= 15 x 15).
    - Highlight visited states `(t, pre_tox[t])` and draw arrows connecting `(t, pre_tox[t]) -> (t+1, post_tox[t])`.
    """
    # TODO (Member 3): Build and return the annotated DP table heatmap Figure using PALETTE colors.
    raise NotImplementedError("TODO (Member 3): Implement plot_dp_table_heatmap in src/visualizations/dp_heatmap.py")
