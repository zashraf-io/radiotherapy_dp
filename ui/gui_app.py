"""Interactive PySide6 desktop GUI for Radiotherapy Fractionation DP planning.

Role 4: Build a PySide6 QMainWindow embedding Matplotlib FigureCanvasQTAgg plots
for plot_clinical_schedule and plot_dp_heatmap, with QMessageBox.critical on ValueError.
"""

import os
import sys

os.environ.setdefault("QT_API", "pyside6")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.constants import APP_TITLE, COURSE_CODE, PALETTE
from core.contract import (
    get_benchmark_params,
    get_mock_dp_result,
    get_mock_greedy_result,
    validate_params,
)
from ui.schedule_chart import plot_clinical_schedule


# ---------------------------------------------------------------------------
# Optional live-module loaders with clean Day-1 mock fallbacks
# ---------------------------------------------------------------------------

def _is_benchmark_params(params):
    """Return True if params matches the canonical 3-day benchmark."""
    b = get_benchmark_params()
    return (
        params["T"] == b["T"]
        and params["M_max"] == b["M_max"]
        and params["R"] == b["R"]
        and params["s0"] == b["s0"]
        and list(params["doses"]) == b["doses"]
        and list(params["tox"]) == b["tox"]
        and list(params["kill"]) == b["kill"]
    )


def _load_presets():
    """Load presets from tests.clinical_presets if implemented, else use built-in benchmark."""
    presets = []
    try:
        from tests.clinical_presets import get_clinical_presets

        loaded = get_clinical_presets()
        if isinstance(loaded, dict):
            presets = list(loaded.values())
        elif isinstance(loaded, list):
            presets = loaded
    except Exception:
        presets = []

    if not presets:
        presets = [get_benchmark_params()]
    return presets


def _run_dp_solver(params):
    """Run live Role 2 + Role 3 DP pipeline; fall back to verified mock on benchmark."""
    try:
        from core.backtracking import reconstruct_schedule
        from core.dp_solver import compute_dp_tables

        dp_table, choice_table = compute_dp_tables(params)
        result = reconstruct_schedule(params, dp_table, choice_table)
        return result, "Live DP Solver"
    except (NotImplementedError, ImportError):
        if _is_benchmark_params(params):
            return get_mock_dp_result(), "Verified Mock Data (3-Day Benchmark)"
        raise ValueError(
            "The live DP solver (core/dp_solver.py & core/backtracking.py) is not yet implemented.\n"
            "On Day 1, please test using the 3-Day Slide Benchmark preset (verified mock data)."
        )


def _run_greedy_solver(params):
    """Run live Role 1 Greedy Max-Kill solver; fall back to mock on benchmark."""
    try:
        from core.greedy_baselines import solve_greedy_max_kill

        return solve_greedy_max_kill(params), "Live Greedy"
    except (NotImplementedError, ImportError):
        if _is_benchmark_params(params):
            return get_mock_greedy_result(), "Mock Greedy"
        return None, "Greedy Unavailable"


def _build_heatmap_figure(params, dp_result):
    """Build Role 3 DP heatmap Figure, or a clean fallback preview if not implemented yet."""
    try:
        from ui.dp_heatmap import plot_dp_heatmap

        fig = plot_dp_heatmap(params, dp_result)
        return fig, True
    except (NotImplementedError, ImportError):
        dp_table = dp_result.get("dp_table", [])
        choice_table = dp_result.get("choice_table", [])
        fig = Figure(figsize=(8.6, 5.8), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        ax.set_facecolor(PALETTE["bg_light"])

        if dp_table:
            import numpy as np

            arr = np.array(dp_table, dtype=float)
            im = ax.imshow(arr, aspect="auto", cmap="Blues", origin="upper")
            fig.colorbar(im, ax=ax, label="Optimal Remaining Tumor Kill")

            n_rows, n_cols = arr.shape
            for r in range(n_rows):
                for c in range(n_cols):
                    val = arr[r, c]
                    txt = f"{val:.1f}"
                    if r < len(choice_table) and c < len(choice_table[r]):
                        txt += f"\n(k={choice_table[r][c]})"
                    color = "white" if val > arr.max() * 0.6 else PALETTE["text_dark"]
                    ax.text(c, r, txt, ha="center", va="center", fontsize=8.5, color=color, fontweight="bold")

            ax.set_xticks(range(n_cols))
            ax.set_xticklabels([f"s={s}" for s in range(n_cols)])
            ax.set_yticks(range(n_rows))
            ax.set_yticklabels([f"t={t}" if t < params["T"] else f"t={t} (base)" for t in range(n_rows)])
            ax.set_xlabel("Starting OAR Toxicity (s)", fontsize=9.5, fontweight="bold", color=PALETTE["text_dark"])
            ax.set_ylabel("Session Index (t)", fontsize=9.5, fontweight="bold", color=PALETTE["text_dark"])
            ax.set_title(
                "DP Table Preview — Role 3 (ui/dp_heatmap.py) Pending Path-Arrow Heatmap",
                fontsize=11,
                fontweight="bold",
                color=PALETTE["navy"],
                pad=10,
            )
            fig.subplots_adjust(left=0.14, right=0.93, top=0.88, bottom=0.13)
        else:
            ax.axis("off")
            ax.text(
                0.5,
                0.5,
                "DP Table Heatmap (ui/dp_heatmap.py — Member 3)\nNo DP table data available.",
                ha="center",
                va="center",
                fontsize=12,
                color=PALETTE["muted_gray"],
            )
        return fig, False


def _add_soft_shadow(widget, blur=16, offset_y=3, alpha=22):
    """Attach a subtle elevation drop shadow for modern card depth."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, offset_y)
    shadow.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(shadow)


# ---------------------------------------------------------------------------
# Styled Dashboard Widgets
# ---------------------------------------------------------------------------

class KpiCard(QFrame):
    """Elevated modern metric card with left accent bar and subtitle pill."""

    def __init__(self, title, icon_text, accent_color, parent=None):
        super().__init__(parent)
        self.accent_color = accent_color
        self.setObjectName("KpiCard")
        self.apply_theme(dark=False)
        _add_soft_shadow(self, blur=18, offset_y=4, alpha=20)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        self.icon_badge = QLabel(icon_text)
        self.icon_badge.setFixedSize(22, 22)
        self.icon_badge.setAlignment(Qt.AlignCenter)
        self.icon_badge.setStyleSheet(
            f"""
            background-color: {accent_color};
            color: #FFFFFF;
            border-radius: 6px;
            font-size: 11px;
            font-weight: bold;
            border: none;
            """
        )

        self.title_label = QLabel(title.upper())
        self.title_label.setStyleSheet(
            f"color: {PALETTE['muted_gray']}; font-size: 9px; font-weight: bold; letter-spacing: 0.4px; border: none; background: transparent;"
        )
        top_row.addWidget(self.icon_badge)
        top_row.addWidget(self.title_label)
        top_row.addStretch()

        self.value_label = QLabel("—")
        self.value_label.setStyleSheet(
            f"color: {PALETTE['text_dark']}; font-size: 22px; font-weight: bold; border: none; background: transparent;"
        )

        self.sub_label = QLabel("")
        self.sub_label.setStyleSheet(
            f"""
            color: {accent_color};
            font-size: 10px;
            font-weight: bold;
            border: none;
            background: transparent;
            """
        )

        layout.addLayout(top_row)
        layout.addWidget(self.value_label)
        layout.addWidget(self.sub_label)

    def apply_theme(self, dark=False):
        card_bg = "#1E293B" if dark else "#FFFFFF"
        border_col = "#334155" if dark else "#E2E8F0"
        val_col = "#F8FAFC" if dark else PALETTE["text_dark"]
        title_col = "#94A3B8" if dark else PALETTE["muted_gray"]
        self.setStyleSheet(
            f"""
            QFrame#KpiCard {{
                background-color: {card_bg};
                border: 1px solid {border_col};
                border-left: 4px solid {self.accent_color};
                border-radius: 10px;
            }}
            """
        )
        if hasattr(self, "value_label"):
            sub_col = "#7DD3FC" if (dark and self.accent_color == PALETTE["navy"]) else self.accent_color
            self.value_label.setStyleSheet(
                f"color: {val_col}; font-size: 22px; font-weight: bold; border: none; background: transparent;"
            )
            self.title_label.setStyleSheet(
                f"color: {title_col}; font-size: 9px; font-weight: bold; letter-spacing: 0.4px; border: none; background: transparent;"
            )
            self.sub_label.setStyleSheet(
                f"color: {sub_col}; font-size: 10px; font-weight: bold; border: none; background: transparent;"
            )

    def set_metric(self, value_text, subtitle=""):
        self.value_label.setText(value_text)
        self.sub_label.setText(subtitle)


class PlotTab(QWidget):
    """Container widget embedding a Matplotlib FigureCanvasQTAgg + compact toolbar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.vbox = QVBoxLayout(self)
        self.vbox.setContentsMargins(8, 6, 8, 8)
        self.vbox.setSpacing(4)
        self.canvas = None
        self.toolbar = None

    def set_figure(self, figure):
        if self.toolbar is not None:
            self.vbox.removeWidget(self.toolbar)
            self.toolbar.deleteLater()
            self.toolbar = None
        if self.canvas is not None:
            self.vbox.removeWidget(self.canvas)
            self.canvas.deleteLater()
            self.canvas = None

        self.canvas = FigureCanvasQTAgg(figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.toolbar.setIconSize(self.toolbar.iconSize() * 0.85)
        self.toolbar.setStyleSheet(
            "QToolBar { background-color: #1E293B; border: 1px solid #334155; border-radius: 6px; padding: 3px; spacing: 3px; }"
        )
        self.vbox.addWidget(self.toolbar)
        self.vbox.addWidget(self.canvas)
        self.canvas.draw()


class RadiotherapyGUI(QMainWindow):
    """Main desktop dashboard for Radiotherapy Fractionation DP optimization."""

    def __init__(self):
        super().__init__()
        self.dark_mode = False
        self.setWindowTitle(f"{APP_TITLE} — {COURSE_CODE}")
        self.resize(1280, 810)
        self.setMinimumSize(1020, 660)

        self.presets = _load_presets()
        self._build_ui()
        self._apply_global_style()
        self._load_preset_into_inputs(self.presets[0])
        self.run_optimization()

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_global_style()
        self.theme_btn.setText("☀ Light" if self.dark_mode else "☾ Dark")

    def _apply_global_style(self):
        if self.dark_mode:
            bg = "#0F172A"
            surface = "#1E293B"
            border = "#334155"
            text = "#F1F5F9"
            muted = "#94A3B8"
            tab_idle = "#1E293B"
            tab_hover = "#334155"
        else:
            bg = "#F1F5F9"
            surface = "#FFFFFF"
            border = "#E2E8F0"
            text = PALETTE["text_dark"]
            muted = PALETTE["muted_gray"]
            tab_idle = "#E2E8F0"
            tab_hover = "#CBD5E1"

        self.setStyleSheet(
            f"""
            QMainWindow, QWidget {{
                background-color: {bg};
                color: {text};
                font-family: "Segoe UI", Arial, sans-serif;
            }}
            QScrollArea {{
                background-color: {bg};
                border: none;
            }}
            QGroupBox {{
                background-color: {surface};
                border: 1px solid {border};
                border-radius: 10px;
                margin-top: 14px;
                padding: 18px 10px 10px 10px;
                font-weight: bold;
                font-size: 11px;
                color: {'#7DD3FC' if self.dark_mode else PALETTE['navy']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 12px;
                padding: 0 6px;
                background-color: {bg};
                color: {'#7DD3FC' if self.dark_mode else PALETTE['navy']};
            }}
            QLabel, QCheckBox {{
                background-color: transparent;
                color: {text};
                font-size: 11px;
            }}
            QSpinBox, QComboBox, QLineEdit {{
                background-color: {'#0F172A' if self.dark_mode else '#F8FAFC'};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 11px;
                color: {text};
            }}
            QSpinBox:focus, QComboBox:focus, QLineEdit:focus {{
                border: 1.5px solid {PALETTE['sky_blue']};
                background-color: {surface};
            }}
            QStatusBar {{
                background-color: {surface};
                color: {muted};
                font-size: 10.5px;
                border-top: 1px solid {border};
                padding: 2px 8px;
            }}
            QTabWidget::pane {{
                background-color: #FFFFFF;
                border: 1px solid {border};
                border-radius: 10px;
            }}
            QTabBar::tab {{
                background-color: {tab_idle};
                color: {text};
                padding: 8px 18px;
                margin-right: 4px;
                margin-bottom: 4px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 11px;
            }}
            QTabBar::tab:hover {{
                background-color: {tab_hover};
            }}
            QTabBar::tab:selected {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PALETTE['navy']}, stop:1 #1D4ED8);
                color: #FFFFFF;
            }}
            """
        )

        if hasattr(self, "kpi_dp"):
            for card in (self.kpi_dp, self.kpi_greedy, self.kpi_gain, self.kpi_peak):
                card.apply_theme(dark=self.dark_mode)

        if hasattr(self, "hint_label"):
            self.hint_label.setStyleSheet(
                f"color: {muted}; font-size: 10px; font-style: italic; background: transparent;"
            )

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 10)
        root.setSpacing(12)

        # ---- Gradient Hero Header ----
        header = QFrame()
        header.setStyleSheet(
            f"""
            QFrame {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0B2545,
                    stop:0.55 {PALETTE['navy']},
                    stop:1 #0F766E
                );
                border-radius: 12px;
            }}
            """
        )
        _add_soft_shadow(header, blur=20, offset_y=4, alpha=35)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)
        header_layout.setSpacing(12)

        # Brand Badge
        brand_icon = QLabel("☢")
        brand_icon.setFixedSize(40, 40)
        brand_icon.setAlignment(Qt.AlignCenter)
        brand_icon.setStyleSheet(
            """
            background-color: rgba(255, 255, 255, 0.14);
            color: #5EEAD4;
            font-size: 20px;
            font-weight: bold;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.22);
            """
        )

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_lbl = QLabel(APP_TITLE)
        title_lbl.setStyleSheet("color: #FFFFFF; font-size: 17px; font-weight: bold; background: transparent;")
        sub_lbl = QLabel(f"{COURSE_CODE}   •   Dynamic Programming vs. Greedy Treatment Planner")
        sub_lbl.setStyleSheet("color: #CBD5E1; font-size: 10.5px; background: transparent;")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)

        self.status_badge = QLabel("● Initializing...")
        self.status_badge.setStyleSheet(
            f"""
            background-color: {PALETTE['emerald']};
            color: #FFFFFF;
            font-size: 10px;
            font-weight: bold;
            padding: 6px 12px;
            border-radius: 12px;
            """
        )

        self.theme_btn = QPushButton("☾ Dark")
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.clicked.connect(self._toggle_theme)
        self.theme_btn.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.14);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 0.28);
                border-radius: 10px;
                padding: 5px 11px;
                font-size: 10.5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.26);
            }
            """
        )

        header_layout.addWidget(brand_icon)
        header_layout.addLayout(title_col)
        header_layout.addStretch()
        header_layout.addWidget(self.status_badge)
        header_layout.addWidget(self.theme_btn)
        root.addWidget(header)

        # ---- Main Content Split ----
        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, stretch=1)

        # Left Panel: Controls
        left_widget = QWidget()
        left_widget.setFixedWidth(305)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        preset_box = QGroupBox("CLINICAL CASE PRESET")
        preset_layout = QVBoxLayout(preset_box)
        self.preset_combo = QComboBox()
        for p in self.presets:
            self.preset_combo.addItem(p["case_name"])
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        preset_layout.addWidget(self.preset_combo)
        left_layout.addWidget(preset_box)

        params_box = QGroupBox("TREATMENT PARAMETERS")
        form = QFormLayout(params_box)
        form.setSpacing(9)

        # Permissive bounds allow live-demo testing of validate_params() ValueError dialog
        self.spin_t = QSpinBox()
        self.spin_t.setRange(-5, 100)
        self.spin_mmax = QSpinBox()
        self.spin_mmax.setRange(-5, 200)
        self.spin_r = QSpinBox()
        self.spin_r.setRange(-5, 100)
        self.spin_s0 = QSpinBox()
        self.spin_s0.setRange(-5, 200)

        form.addRow("Sessions (T):", self.spin_t)
        form.addRow("Safety Limit (M_max):", self.spin_mmax)
        form.addRow("Recovery / Night (R):", self.spin_r)
        form.addRow("Starting Toxicity (s0):", self.spin_s0)

        self.edit_doses = QLineEdit()
        self.edit_tox = QLineEdit()
        self.edit_kill = QLineEdit()
        self.edit_doses.setPlaceholderText("e.g. 0.0, 1.0, 2.0")
        self.edit_tox.setPlaceholderText("e.g. 0, 3, 5")
        self.edit_kill.setPlaceholderText("e.g. 0.0, 11.0, 19.0")

        form.addRow("Doses (Gy):", self.edit_doses)
        form.addRow("OAR Tox (int):", self.edit_tox)
        form.addRow("Tumor Kill:", self.edit_kill)

        self.chk_greedy = QCheckBox("Compare with Greedy Baseline")
        self.chk_greedy.setChecked(True)
        form.addRow(self.chk_greedy)
        left_layout.addWidget(params_box)

        # Action Buttons
        btn_run = QPushButton("▶  Run Optimization")
        btn_run.setCursor(Qt.PointingHandCursor)
        btn_run.setStyleSheet(
            f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PALETTE['navy']}, stop:1 #1D4ED8);
                color: #FFFFFF;
                font-weight: bold;
                font-size: 12px;
                padding: 10px;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1E40AF, stop:1 {PALETTE['sky_blue']});
            }}
            """
        )
        btn_run.clicked.connect(self.run_optimization)

        btn_reset = QPushButton("↺  Reset to 3-Day Benchmark")
        btn_reset.setCursor(Qt.PointingHandCursor)
        btn_reset.setStyleSheet(
            f"""
            QPushButton {{
                background-color: #FFFFFF;
                color: {PALETTE['navy']};
                font-weight: bold;
                font-size: 11px;
                padding: 8px;
                border-radius: 8px;
                border: 1.5px solid {PALETTE['navy']};
            }}
            QPushButton:hover {{
                background-color: #E2E8F0;
            }}
            """
        )
        btn_reset.clicked.connect(self._reset_to_benchmark)

        self.hint_label = QLabel("Tip: Set T = 0 or s0 > M_max to trigger\nQMessageBox.critical validation error.")
        self.hint_label.setAlignment(Qt.AlignCenter)

        left_layout.addWidget(btn_run)
        left_layout.addWidget(btn_reset)
        left_layout.addWidget(self.hint_label)
        left_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setFixedWidth(315)
        scroll.setWidget(left_widget)
        body.addWidget(scroll)

        # Right Panel: KPIs + Tabbed Visualizations & Trace
        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)
        body.addLayout(right_layout, stretch=1)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.kpi_dp = KpiCard("DP Optimal Kill", "★", PALETTE["navy"])
        self.kpi_greedy = KpiCard("Greedy Baseline", "≈", PALETTE["amber"])
        self.kpi_gain = KpiCard("DP Advantage", "▲", PALETTE["emerald"])
        self.kpi_peak = KpiCard("Peak OAR Tox", "♥", PALETTE["crimson_limit"])
        kpi_row.addWidget(self.kpi_dp)
        kpi_row.addWidget(self.kpi_greedy)
        kpi_row.addWidget(self.kpi_gain)
        kpi_row.addWidget(self.kpi_peak)
        right_layout.addLayout(kpi_row)

        self.tabs = QTabWidget()
        self.schedule_tab = PlotTab()
        self.heatmap_tab = PlotTab()
        self.trace_text = QTextEdit()
        self.trace_text.setReadOnly(True)
        self.trace_text.setFont(QFont("Consolas", 9.5))
        self.trace_text.setStyleSheet(
            "background-color: #FFFFFF; color: #0F172A; border: none; padding: 12px; border-radius: 8px;"
        )

        self.tabs.addTab(self.schedule_tab, "📊  Clinical Schedule")
        self.tabs.addTab(self.heatmap_tab, "🗺  DP Table Heatmap")
        self.tabs.addTab(self.trace_text, "📋  Execution Trace")
        right_layout.addWidget(self.tabs, stretch=1)

        self.statusBar().showMessage("Ready — Radiotherapy Fractionation DP Planner")

    def _load_preset_into_inputs(self, params):
        self.spin_t.setValue(int(params["T"]))
        self.spin_mmax.setValue(int(params["M_max"]))
        self.spin_r.setValue(int(params["R"]))
        self.spin_s0.setValue(int(params["s0"]))
        self.edit_doses.setText(", ".join(f"{x:g}" for x in params["doses"]))
        self.edit_tox.setText(", ".join(str(x) for x in params["tox"]))
        self.edit_kill.setText(", ".join(f"{x:g}" for x in params["kill"]))

    def _on_preset_changed(self, index):
        if 0 <= index < len(self.presets):
            self._load_preset_into_inputs(self.presets[index])

    def _reset_to_benchmark(self):
        self.preset_combo.setCurrentIndex(0)
        self._load_preset_into_inputs(get_benchmark_params())
        self.chk_greedy.setChecked(True)
        self.run_optimization()

    def _parse_params_from_ui(self):
        """Read UI fields into a plain params dict and validate via core.contract.validate_params."""
        try:
            doses = [float(x.strip()) for x in self.edit_doses.text().split(",") if x.strip() != ""]
        except ValueError as exc:
            raise ValueError(f"Doses must be comma-separated numbers. ({exc})") from exc

        try:
            tox = [int(x.strip()) for x in self.edit_tox.text().split(",") if x.strip() != ""]
        except ValueError as exc:
            raise ValueError(f"OAR Toxicity values must be comma-separated integers. ({exc})") from exc

        try:
            kill = [float(x.strip()) for x in self.edit_kill.text().split(",") if x.strip() != ""]
        except ValueError as exc:
            raise ValueError(f"Tumor Kill values must be comma-separated numbers. ({exc})") from exc

        params = {
            "case_name": self.preset_combo.currentText() or "Custom Case",
            "T": self.spin_t.value(),
            "M_max": self.spin_mmax.value(),
            "R": self.spin_r.value(),
            "s0": self.spin_s0.value(),
            "doses": doses,
            "tox": tox,
            "kill": kill,
        }
        validate_params(params)
        return params

    def run_optimization(self):
        """Validate inputs, run DP (and optional Greedy), and refresh KPIs, plots, and trace."""
        try:
            params = self._parse_params_from_ui()
            dp_result, dp_source = _run_dp_solver(params)

            greedy_result = None
            if self.chk_greedy.isChecked():
                greedy_result, _ = _run_greedy_solver(params)

        except ValueError as exc:
            QMessageBox.critical(self, "Invalid Clinical Parameters", str(exc))
            self.statusBar().showMessage(f"Validation error: {exc}")
            return

        # Update status pill
        is_mock = "Mock" in dp_source
        badge_color = PALETTE["amber"] if is_mock else PALETTE["emerald"]
        self.status_badge.setText(f"●  {dp_source}")
        self.status_badge.setStyleSheet(
            f"""
            background-color: {badge_color};
            color: #FFFFFF;
            font-size: 10px;
            font-weight: bold;
            padding: 6px 12px;
            border-radius: 12px;
            """
        )

        # Update KPI cards
        dp_kill = float(dp_result["max_kill"])
        dp_sched = ", ".join(f"{d:.1f}" for d in dp_result["schedule_gy"])
        self.kpi_dp.set_metric(f"{dp_kill:.1f}", f"[{dp_sched}] Gy")

        max_peak = max(dp_result["peak_tox"]) if dp_result["peak_tox"] else 0
        m_max = params["M_max"]
        safety_note = "✓ SAFE (≤ M_max)" if max_peak <= m_max else "⚠ EXCEEDS LIMIT!"
        self.kpi_peak.set_metric(f"{max_peak} / {m_max}", safety_note)

        if greedy_result is not None:
            gr_kill = float(greedy_result["max_kill"])
            gr_sched = ", ".join(f"{d:.1f}" for d in greedy_result["schedule_gy"])
            gain = dp_kill - gr_kill
            pct = (gain / gr_kill * 100.0) if gr_kill > 0 else 0.0
            self.kpi_greedy.set_metric(f"{gr_kill:.1f}", f"[{gr_sched}] Gy")
            self.kpi_gain.set_metric(f"{gain:+.1f}", f"{pct:+.1f}% vs. Greedy")
        else:
            self.kpi_greedy.set_metric("N/A", "Comparison off")
            self.kpi_gain.set_metric("—", "Enable Greedy to compare")

        # Update Matplotlib Tabs
        sched_fig = plot_clinical_schedule(params, dp_result, greedy_result)
        self.schedule_tab.set_figure(sched_fig)

        heatmap_fig, is_live_heatmap = _build_heatmap_figure(params, dp_result)
        self.heatmap_tab.set_figure(heatmap_fig)
        if is_live_heatmap:
            self.tabs.setTabText(1, "🗺  DP Table Heatmap")
        else:
            self.tabs.setTabText(1, "🗺  DP Table Heatmap (Preview)")

        # Update Rich HTML Trace Tab
        self._update_trace_view(params, dp_result, greedy_result, dp_source)
        self.statusBar().showMessage(
            f"Solved '{params['case_name']}' ({dp_source})  •  DP Kill = {dp_kill:.1f}  •  Peak Tox = {max_peak}/{m_max}"
        )

    def _update_trace_view(self, params, dp_result, greedy_result, dp_source):
        dp_steps_html = "".join(
            f"<li style='margin:6px 0; color:#1E293B;'><code>{step}</code></li>"
            for step in dp_result.get("trace_steps", [])
        )
        greedy_html = ""
        if greedy_result is not None:
            gr_steps_html = "".join(
                f"<li style='margin:6px 0; color:#1E293B;'><code>{step}</code></li>"
                for step in greedy_result.get("trace_steps", [])
            )
            diff = dp_result["max_kill"] - greedy_result["max_kill"]
            greedy_html = f"""
            <div style="background:#FFFBEB; border-left:4px solid {PALETTE['amber']}; border-radius:6px; padding:12px 14px; margin-top:14px;">
                <h3 style="margin:0 0 6px 0; color:#B45309;">[2] {greedy_result.get('method_name', 'Greedy')} — Total Kill: {greedy_result['max_kill']:.1f}</h3>
                <p style="margin:0 0 6px 0; color:#475569;">
                    <b>Schedule (Gy):</b> {greedy_result['schedule_gy']} &nbsp;|&nbsp;
                    <b>Dose Indices:</b> {greedy_result['dose_indices']}
                </p>
                <ul style="margin:4px 0 0 18px; padding:0;">{gr_steps_html}</ul>
            </div>
            <div style="background:#ECFDF5; border:1px solid #A7F3D0; border-radius:6px; padding:10px 14px; margin-top:14px; color:#065F46;">
                <b>Summary:</b> Dynamic Programming improves total tumor kill by <b>{diff:+.1f}</b> over Greedy
                while keeping acute OAR toxicity &le; <b>{params['M_max']}</b>.
            </div>
            """

        html = f"""
        <div style="font-family:'Segoe UI', Arial, sans-serif; color:#0F172A;">
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:12px 14px; margin-bottom:14px;">
                <h2 style="margin:0 0 6px 0; color:{PALETTE['navy']};">{params['case_name']}</h2>
                <p style="margin:0; font-size:12px; color:#475569;">
                    <b>T</b> = {params['T']} &nbsp;|&nbsp;
                    <b>M_max</b> = {params['M_max']} &nbsp;|&nbsp;
                    <b>R</b> = {params['R']} &nbsp;|&nbsp;
                    <b>s0</b> = {params['s0']} &nbsp;|&nbsp;
                    <b>Source:</b> {dp_source}
                </p>
                <p style="margin:4px 0 0 0; font-size:12px; color:#64748B;">
                    <b>Doses (Gy):</b> {params['doses']} &nbsp;|&nbsp;
                    <b>OAR Tox:</b> {params['tox']} &nbsp;|&nbsp;
                    <b>Tumor Kill:</b> {params['kill']}
                </p>
            </div>
            <div style="background:#EFF6FF; border-left:4px solid {PALETTE['navy']}; border-radius:6px; padding:12px 14px;">
                <h3 style="margin:0 0 6px 0; color:{PALETTE['navy']};">[1] {dp_result.get('method_name', 'Dynamic Programming')} — Total Kill: {dp_result['max_kill']:.1f}</h3>
                <p style="margin:0 0 6px 0; color:#475569;">
                    <b>Schedule (Gy):</b> {dp_result['schedule_gy']} &nbsp;|&nbsp;
                    <b>Dose Indices:</b> {dp_result['dose_indices']}
                </p>
                <ul style="margin:4px 0 0 18px; padding:0;">{dp_steps_html}</ul>
            </div>
            {greedy_html}
        </div>
        """
        self.trace_text.setHtml(html)


def launch_gui():
    """Launch the PySide6 dashboard (preset dropdown, T/M_max/R/s0 controls, KPIs, plots, trace)."""
    app = QApplication.instance() or QApplication(sys.argv)
    window = RadiotherapyGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch_gui()
