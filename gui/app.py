"""Interactive PySide6 desktop GUI for Radiotherapy Fractionation & Organ Toxicity DP planning.

Assigned Owner: Member 4
"""


def launch_gui(use_mock_fallback: bool = True) -> None:
    """Launch the PySide6 (`QMainWindow`) interactive treatment-planning dashboard.

    Required UI elements (Rubric 1.c):
    1. Preset selector (`QComboBox`) loading presets from `src/clinical_presets.py` (benchmark fallback).
    2. Interactive parameter controls (`QSpinBox` for `T`, `M_max`, `s0`, and `QSlider` + label for `R`).
    3. 'Run DP vs. Greedy' (`QPushButton`) calling `compare_dp_vs_greedy(params)` with graceful
       `QMessageBox.critical` dialog handling on `ValueError` (and Day-1 mock fallback if `NotImplementedError`).
    4. KPI comparison cards (`DP Max Kill`, `Greedy Max Kill`, `% Clinical Gain`, `Peak OAR Tox / M_max`).
    5. `QTabWidget` embedding Matplotlib `FigureCanvasQTAgg` canvases for `plot_clinical_schedule`
       and `plot_dp_table_heatmap`.
    6. Read-only monospace `QPlainTextEdit` showing step-by-step backtracking trace (`result.trace_steps`).
    """
    # TODO (Member 4): Build and verify the PySide6 QMainWindow dashboard using PALETTE colors.
    raise NotImplementedError("TODO (Member 4): Implement launch_gui in gui/app.py")
