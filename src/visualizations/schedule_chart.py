"""Clinical daily dose bar chart and Organ-at-Risk toxicity trajectory vs. safety ceiling.

Assigned Owner: Member 4
"""

import matplotlib.figure
from src.contract import FractionationParams, FractionationResult


def plot_clinical_schedule(
    params: FractionationParams,
    dp_result: FractionationResult,
    greedy_result: FractionationResult | None = None,
) -> matplotlib.figure.Figure:
    """Create a 2-panel clinical chart comparing daily doses (Gy) and OAR toxicity vs. M_max.

    Requirements:
    - Do NOT call `plt.show()`; return a `matplotlib.figure.Figure` for `FigureCanvasQTAgg`.
    - Top subplot: Daily delivered dose bars (`schedule_gy`) across sessions `1 .. T`
      (side-by-side with `greedy_result.schedule_gy` when provided).
    - Bottom subplot: Acute `peak_tox` and post-recovery `post_tox` curves vs. a horizontal
      crimson dashed safety threshold at `y = params.M_max`.
    """
    # TODO (Member 4): Build and return the dual-panel clinical dose & toxicity Figure.
    raise NotImplementedError("TODO (Member 4): Implement plot_clinical_schedule in src/visualizations/schedule_chart.py")
