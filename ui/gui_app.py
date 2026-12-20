"""Clean, fast PySide6 desktop GUI for the Radiotherapy DP Planner.

Role 4: QMainWindow with embedded Matplotlib tabs and ValueError popups.
"""

import os
import sys
import time

os.environ.setdefault("QT_API", "pyside6")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.constants import APP_TITLE, COURSE_CODE, EPS, PALETTE
from core.contract import (
    compute_next_toxicity,
    get_benchmark_params,
    get_mock_dp_result,
    get_mock_greedy_result,
    is_dose_feasible,
    validate_params,
)
from ui.schedule_chart import plot_clinical_schedule


def _is_benchmark_params(params):
    """Return True if params match the 3-day benchmark."""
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
    """Load presets from tests.clinical_presets, or fall back to benchmark."""
    try:
        from tests.clinical_presets import get_clinical_presets

        data = get_clinical_presets()
        if isinstance(data, dict) and data:
            return list(data.values())
    except Exception:
        pass
    return [get_benchmark_params()]


def _fallback_dp_solve(params):
    """Small local DP fallback so all presets work while core/dp_solver.py is TODO."""
    T = params["T"]
    M_max = params["M_max"]
    R = params["R"]
    s0 = params["s0"]
    doses = params["doses"]
    tox = params["tox"]
    kill = params["kill"]

    dp_table = [[0.0] * (M_max + 1) for _ in range(T + 1)]
    choice_table = [[0] * (M_max + 1) for _ in range(T)]

    for t in range(T - 1, -1, -1):
        for s in range(M_max + 1):
            best_kill = -1.0
            best_k = 0
            for k in range(len(doses)):
                if not is_dose_feasible(s, tox[k], M_max):
                    continue
                nxt = compute_next_toxicity(s, tox[k], R)
                cand = kill[k] + dp_table[t + 1][nxt]
                if cand > best_kill + EPS:
                    best_kill = cand
                    best_k = k
            dp_table[t][s] = best_kill
            choice_table[t][s] = best_k

    # Reconstruct path forward from s0
    s = s0
    dose_indices, schedule_gy = [], []
    pre_tox, peak_tox, post_tox, trace_steps = [], [], [], []
    for t in range(T):
        k = choice_table[t][s]
        pk = s + tox[k]
        nxt = compute_next_toxicity(s, tox[k], R)
        dose_indices.append(k)
        schedule_gy.append(doses[k])
        pre_tox.append(s)
        peak_tox.append(pk)
        post_tox.append(nxt)
        trace_steps.append(
            f"Day {t + 1} (t={t}): s={s} -> {doses[k]:.1f} Gy (idx={k}, +{tox[k]} tox, +{kill[k]:.1f} kill) -> peak={pk} -> next={nxt}"
        )
        s = nxt

    return {
        "method_name": "Dynamic Programming (Preview)",
        "max_kill": dp_table[0][s0],
        "dose_indices": dose_indices,
        "schedule_gy": schedule_gy,
        "pre_tox": pre_tox,
        "peak_tox": peak_tox,
        "post_tox": post_tox,
        "trace_steps": trace_steps,
        "dp_table": dp_table,
        "choice_table": choice_table,
    }


def _run_dp_solver(params):
    """Run live DP solver if ready; otherwise use mock/preview fallback."""
    try:
        from core.backtracking import reconstruct_schedule
        from core.dp_solver import compute_dp_tables

        dp_table, choice_table = compute_dp_tables(params)
        return reconstruct_schedule(params, dp_table, choice_table), "Live DP"
    except (NotImplementedError, ImportError):
        if _is_benchmark_params(params):
            return get_mock_dp_result(), "Mock DP (benchmark)"
        return _fallback_dp_solve(params), "Preview DP (fallback)"


def _run_greedy_solver(params):
    """Run live Greedy Max-Kill solver; fall back to mock on benchmark."""
    try:
        from core.greedy_baselines import solve_greedy_max_kill

        return solve_greedy_max_kill(params)
    except (NotImplementedError, ImportError):
        if _is_benchmark_params(params):
            return get_mock_greedy_result()
        return None


def _build_heatmap_figure(params, dp_result):
    """Build Role 3 DP heatmap, or a fast simple preview if unavailable."""
    try:
        from ui.dp_heatmap import plot_dp_heatmap

        # Role 3's heatmap expects 'schedule' and 'total_kill' keys as well
        safe_res = dict(dp_result)
        safe_res.setdefault("schedule", dp_result.get("schedule_gy", []))
        safe_res.setdefault("total_kill", dp_result.get("max_kill", 0.0))
        fig = plot_dp_heatmap(params, safe_res)

        # Move legend outside the heatmap grid so it never hides table cells
        if fig.axes:
            ax = fig.axes[0]
            leg = ax.get_legend()
            if leg is not None:
                handles, labels = ax.get_legend_handles_labels()
                leg.remove()
                ax.legend(
                    handles,
                    labels,
                    loc="lower center",
                    bbox_to_anchor=(0.5, 1.01),
                    ncol=2,
                    fontsize=8.5,
                    frameon=True,
                    facecolor="white",
                    edgecolor="#DDE3EA",
                )
                ax.set_title(
                    ax.get_title(),
                    pad=30,
                    fontsize=10.5,
                    color=PALETTE["navy"],
                    fontweight="bold",
                )
        return fig, True
    except (NotImplementedError, ImportError):
        dp_table = dp_result.get("dp_table", [])
        fig = Figure(figsize=(7.6, 4.8), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        if dp_table:
            arr = np.array(dp_table, dtype=float)
            im = ax.imshow(arr, aspect="auto", cmap="Blues", origin="lower")
            fig.colorbar(im, ax=ax, label="Remaining Kill")
            ax.set_xlabel("Starting OAR Toxicity (s)")
            ax.set_ylabel("Session (t)")
            ax.set_title("DP Table Preview")
            fig.tight_layout()
        else:
            ax.axis("off")
            ax.text(0.5, 0.5, "No DP table data.", ha="center", va="center")
        return fig, False


def _apply_clean_palette(app):
    """Use Qt Fusion style with a calm, flat light palette."""
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor("#F4F6F9"))
    pal.setColor(QPalette.WindowText, QColor("#1E293B"))
    pal.setColor(QPalette.Base, QColor("#FFFFFF"))
    pal.setColor(QPalette.AlternateBase, QColor("#F8FAFC"))
    pal.setColor(QPalette.Text, QColor("#1E293B"))
    pal.setColor(QPalette.Button, QColor("#FFFFFF"))
    pal.setColor(QPalette.ButtonText, QColor("#1E293B"))
    pal.setColor(QPalette.Highlight, QColor(PALETTE["navy"]))
    pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    app.setPalette(pal)


class StatCard(QFrame):
    """Minimal flat metric card with transparent labels."""

    def __init__(self, title):
        super().__init__()
        self.setObjectName("StatCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("color: #64748B; font-size: 11px; background: transparent;")

        self.lbl_value = QLabel("-")
        self.lbl_value.setStyleSheet("color: #0F172A; font-size: 20px; font-weight: 600; background: transparent;")

        self.lbl_sub = QLabel("")
        self.lbl_sub.setStyleSheet("color: #475569; font-size: 10px; background: transparent;")

        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_value)
        layout.addWidget(self.lbl_sub)

    def set_data(self, value_text, sub_text=""):
        self.lbl_value.setText(value_text)
        self.lbl_sub.setText(sub_text)


class PlotTab(QWidget):
    """Fast Matplotlib container that reuses its canvas and closes old figures."""

    def __init__(self):
        super().__init__()
        self.vbox = QVBoxLayout(self)
        self.vbox.setContentsMargins(6, 6, 6, 6)
        self.vbox.setSpacing(2)
        self.canvas = None
        self.toolbar = None
        self.current_fig = None

    def show_figure(self, fig, refit=False):
        if self.current_fig is not None:
            plt.close(self.current_fig)
        self.current_fig = fig

        if self.canvas is None:
            self.canvas = FigureCanvasQTAgg(fig)
            self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.canvas.setMinimumSize(320, 260)
            self.toolbar = NavigationToolbar2QT(self.canvas, self)
            self.vbox.addWidget(self.toolbar)
            self.vbox.addWidget(self.canvas)
        else:
            # Keep the canvas pixel size & DPI locked across Run/Reset on HiDPI screens
            dpr = self.canvas.device_pixel_ratio
            if hasattr(fig, "_original_dpi"):
                fig._set_dpi(fig._original_dpi * dpr, forward=False)
            w_px = self.canvas.width() * dpr
            h_px = self.canvas.height() * dpr
            if w_px > 100 and h_px > 100:
                fig.set_size_inches(w_px / fig.dpi, h_px / fig.dpi, forward=False)
            self.canvas.figure = fig
            fig.set_canvas(self.canvas)
            self.toolbar.update()

        if refit:
            fig.subplots_adjust(left=0.08, right=0.95, top=0.79, bottom=0.14)

        self.canvas.draw()


class RadiotherapyGUI(QMainWindow):
    """Main desktop dashboard for Radiotherapy Fractionation DP."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} — {COURSE_CODE}")
        self.resize(1180, 740)
        self.setMinimumSize(940, 620)

        self.run_count = 0
        self.presets = _load_presets()
        self.last_state = None
        self.dirty_tabs = {0: False, 1: False}

        self._build_ui()
        self._apply_qss()
        self._load_preset(self.presets[0])
        self.run_optimization(action="Ready")

    def _apply_qss(self):
        # Targeted selectors only (avoids global background bleeding into labels)
        self.setStyleSheet(
            f"""
            QFrame#HeaderBar {{
                background-color: #FFFFFF;
                border-bottom: 1px solid #DDE3EA;
            }}
            QFrame#SidePanel, QFrame#StatCard {{
                background-color: #FFFFFF;
                border: 1px solid #DDE3EA;
                border-radius: 6px;
            }}
            QPushButton#PrimaryBtn {{
                background-color: {PALETTE['navy']};
                color: #FFFFFF;
                border: none;
                border-radius: 5px;
                padding: 8px 12px;
                font-weight: 600;
            }}
            QPushButton#PrimaryBtn:hover {{
                background-color: #214E82;
            }}
            QPushButton#PrimaryBtn:pressed {{
                background-color: #102B4A;
            }}
            QPushButton#SecondaryBtn {{
                background-color: #FFFFFF;
                color: #334155;
                border: 1px solid #CBD5E1;
                border-radius: 5px;
                padding: 7px 12px;
            }}
            QPushButton#SecondaryBtn:hover {{
                background-color: #F1F5F9;
            }}
            QTabWidget::pane {{
                background-color: #FFFFFF;
                border: 1px solid #DDE3EA;
                border-radius: 6px;
            }}
            QTabBar::tab {{
                background-color: #E7ECF2;
                color: #334155;
                padding: 7px 16px;
                margin-right: 4px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }}
            QTabBar::tab:selected {{
                background-color: #FFFFFF;
                color: {PALETTE['navy']};
                font-weight: 600;
                border: 1px solid #DDE3EA;
                border-bottom: none;
            }}
            QStatusBar {{
                background-color: #FFFFFF;
                border-top: 1px solid #DDE3EA;
                color: #475569;
            }}
            """
        )

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(18, 11, 18, 11)

        title_lbl = QLabel(APP_TITLE)
        title_lbl.setStyleSheet(
            f"font-size: 16px; font-weight: 600; color: {PALETTE['navy']}; background: transparent;"
        )
        sub_lbl = QLabel(COURSE_CODE)
        sub_lbl.setStyleSheet("font-size: 11px; color: #64748B; background: transparent;")

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title_box.addWidget(title_lbl)
        title_box.addWidget(sub_lbl)

        self.source_lbl = QLabel("")
        self.source_lbl.setStyleSheet("font-size: 11px; color: #475569; background: transparent;")

        h_layout.addLayout(title_box)
        h_layout.addStretch()
        h_layout.addWidget(self.source_lbl)
        root.addWidget(header)

        # Main workspace
        body = QHBoxLayout()
        body.setContentsMargins(14, 14, 14, 12)
        body.setSpacing(14)
        root.addLayout(body, stretch=1)

        # Left control panel
        side = QFrame()
        side.setObjectName("SidePanel")
        side.setFixedWidth(290)
        s_layout = QVBoxLayout(side)
        s_layout.setContentsMargins(14, 14, 14, 14)
        s_layout.setSpacing(10)

        sec_preset = QLabel("Clinical Preset")
        sec_preset.setStyleSheet(f"font-weight: 600; color: {PALETTE['navy']}; background: transparent;")
        self.preset_combo = QComboBox()
        for p in self.presets:
            self.preset_combo.addItem(p["case_name"])
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)

        s_layout.addWidget(sec_preset)
        s_layout.addWidget(self.preset_combo)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("color: #E2E8F0;")
        s_layout.addWidget(divider)

        sec_params = QLabel("Parameters")
        sec_params.setStyleSheet(f"font-weight: 600; color: {PALETTE['navy']}; background: transparent;")
        s_layout.addWidget(sec_params)

        form = QFormLayout()
        form.setVerticalSpacing(8)
        form.setHorizontalSpacing(10)

        # Wide ranges let users test invalid-input validation popups
        self.spin_t = QSpinBox()
        self.spin_t.setRange(-5, 100)
        self.spin_mmax = QSpinBox()
        self.spin_mmax.setRange(-5, 200)
        self.spin_r = QSpinBox()
        self.spin_r.setRange(-5, 100)
        self.spin_s0 = QSpinBox()
        self.spin_s0.setRange(-5, 200)

        self.edit_doses = QLineEdit()
        self.edit_tox = QLineEdit()
        self.edit_kill = QLineEdit()

        for text, widget in [
            ("Sessions (T)", self.spin_t),
            ("Limit (M_max)", self.spin_mmax),
            ("Recovery (R)", self.spin_r),
            ("Start tox (s0)", self.spin_s0),
            ("Doses (Gy)", self.edit_doses),
            ("OAR Tox", self.edit_tox),
            ("Tumor Kill", self.edit_kill),
        ]:
            lbl = QLabel(text)
            lbl.setStyleSheet("color: #334155; background: transparent;")
            form.addRow(lbl, widget)

        s_layout.addLayout(form)

        self.chk_greedy = QCheckBox("Compare with Greedy")
        self.chk_greedy.setChecked(True)
        self.chk_greedy.setStyleSheet("color: #334155; background: transparent; padding-top: 2px;")
        self.chk_greedy.toggled.connect(self._on_greedy_toggled)
        s_layout.addWidget(self.chk_greedy)

        s_layout.addSpacing(4)

        self.btn_run = QPushButton("Run Optimization")
        self.btn_run.setObjectName("PrimaryBtn")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(lambda: self.run_optimization(action="Run"))

        self.btn_reset = QPushButton("Reset to Benchmark")
        self.btn_reset.setObjectName("SecondaryBtn")
        self.btn_reset.setCursor(Qt.PointingHandCursor)
        self.btn_reset.clicked.connect(self._reset_to_benchmark)

        s_layout.addWidget(self.btn_run)
        s_layout.addWidget(self.btn_reset)
        s_layout.addStretch()

        hint = QLabel("Tip: Set T = 0 or s0 > M_max to test error validation.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748B; font-size: 10.5px; background: transparent;")
        s_layout.addWidget(hint)

        body.addWidget(side)

        # Right workspace: stat cards + tabs
        right = QVBoxLayout()
        right.setSpacing(12)
        body.addLayout(right, stretch=1)

        cards = QHBoxLayout()
        cards.setSpacing(10)
        self.kpi_dp = StatCard("DP Optimal Kill")
        self.kpi_greedy = StatCard("Greedy Kill")
        self.kpi_gain = StatCard("DP Advantage")
        self.kpi_peak = StatCard("Peak Toxicity")
        for c in (self.kpi_dp, self.kpi_greedy, self.kpi_gain, self.kpi_peak):
            cards.addWidget(c)
        right.addLayout(cards)

        self.tabs = QTabWidget()
        self.schedule_tab = PlotTab()
        self.heatmap_tab = PlotTab()
        self.trace_text = QTextEdit()
        self.trace_text.setReadOnly(True)
        self.trace_text.setFont(QFont("Consolas", 10))
        self.trace_text.setFrameShape(QFrame.NoFrame)

        self.tabs.addTab(self.schedule_tab, "Clinical Schedule")
        self.tabs.addTab(self.heatmap_tab, "DP Heatmap")
        self.tabs.addTab(self.trace_text, "Execution Trace")
        self.tabs.currentChanged.connect(self._render_active_tab)
        right.addWidget(self.tabs, stretch=1)

        self.statusBar().showMessage("Ready")

    def _load_preset(self, params):
        self.spin_t.setValue(int(params["T"]))
        self.spin_mmax.setValue(int(params["M_max"]))
        self.spin_r.setValue(int(params["R"]))
        self.spin_s0.setValue(int(params["s0"]))
        self.edit_doses.setText(", ".join(f"{x:g}" for x in params["doses"]))
        self.edit_tox.setText(", ".join(str(x) for x in params["tox"]))
        self.edit_kill.setText(", ".join(f"{x:g}" for x in params["kill"]))

    def _on_preset_changed(self, index):
        if 0 <= index < len(self.presets):
            self._load_preset(self.presets[index])
            self.run_optimization(action="Preset")

    def _on_greedy_toggled(self):
        if self.last_state is not None:
            self.run_optimization(action="Compare")

    def _reset_to_benchmark(self):
        self.preset_combo.blockSignals(True)
        self.preset_combo.setCurrentIndex(0)
        self.preset_combo.blockSignals(False)
        self.chk_greedy.blockSignals(True)
        self.chk_greedy.setChecked(True)
        self.chk_greedy.blockSignals(False)
        self._load_preset(get_benchmark_params())
        self.run_optimization(action="Reset")

    def _parse_params(self):
        """Read UI fields into a plain params dict and validate."""
        try:
            doses = [float(x.strip()) for x in self.edit_doses.text().split(",") if x.strip()]
        except ValueError as exc:
            raise ValueError(f"Doses must be comma-separated numbers. ({exc})") from exc

        try:
            tox = [int(x.strip()) for x in self.edit_tox.text().split(",") if x.strip()]
        except ValueError as exc:
            raise ValueError(f"OAR Tox must be comma-separated integers. ({exc})") from exc

        try:
            kill = [float(x.strip()) for x in self.edit_kill.text().split(",") if x.strip()]
        except ValueError as exc:
            raise ValueError(f"Tumor Kill must be comma-separated numbers. ({exc})") from exc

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

    def _render_active_tab(self, index):
        """Lazy plot rendering: draw only the visible tab when needed."""
        if self.last_state is None or not self.dirty_tabs.get(index, False):
            return

        params, dp_result, greedy_result = self.last_state
        if index == 0:
            self.schedule_tab.show_figure(plot_clinical_schedule(params, dp_result, greedy_result))
        elif index == 1:
            fig, is_live = _build_heatmap_figure(params, dp_result)
            self.heatmap_tab.show_figure(fig, refit=True)
            self.tabs.setTabText(1, "DP Heatmap" if is_live else "DP Heatmap (Preview)")
        self.dirty_tabs[index] = False

    def run_optimization(self, action="Run"):
        """Validate inputs, solve, update stats/trace, and redraw active tab."""
        t0 = time.perf_counter()
        try:
            params = self._parse_params()
            dp_result, dp_source = _run_dp_solver(params)
            greedy_result = _run_greedy_solver(params) if self.chk_greedy.isChecked() else None
        except ValueError as exc:
            QMessageBox.critical(self, "Invalid Parameters", str(exc))
            self.statusBar().showMessage(f"Validation error: {exc}")
            return

        self.run_count += 1
        self.source_lbl.setText(f"Solver: {dp_source}")

        dp_kill = float(dp_result["max_kill"])
        dp_sched = ", ".join(f"{d:.1f}" for d in dp_result["schedule_gy"])
        self.kpi_dp.set_data(f"{dp_kill:.1f}", f"[{dp_sched}] Gy")

        max_peak = max(dp_result["peak_tox"]) if dp_result["peak_tox"] else 0
        m_max = params["M_max"]
        self.kpi_peak.set_data(f"{max_peak} / {m_max}", "Within limit" if max_peak <= m_max else "Exceeds limit")

        if greedy_result is not None:
            gr_kill = float(greedy_result["max_kill"])
            gr_sched = ", ".join(f"{d:.1f}" for d in greedy_result["schedule_gy"])
            gain = dp_kill - gr_kill
            pct = (gain / gr_kill * 100.0) if gr_kill > 0 else 0.0
            self.kpi_greedy.set_data(f"{gr_kill:.1f}", f"[{gr_sched}] Gy")
            self.kpi_gain.set_data(f"{gain:+.1f}", f"{pct:+.1f}% vs Greedy")
        else:
            self.kpi_greedy.set_data("-", "Off")
            self.kpi_gain.set_data("-", "")

        # Update plain-text trace
        lines = [
            f"Case   : {params['case_name']}",
            f"Params : T={params['T']}, M_max={params['M_max']}, R={params['R']}, s0={params['s0']}",
            f"Doses  : {params['doses']}",
            f"Tox    : {params['tox']}",
            f"Kill   : {params['kill']}",
            f"Solver : {dp_source}",
            "",
            f"[DP] Total Kill = {dp_kill:.2f} | Schedule = {dp_result['schedule_gy']}",
        ]
        for step in dp_result.get("trace_steps", []):
            lines.append(f"  {step}")

        if greedy_result is not None:
            lines.append("")
            lines.append(
                f"[{greedy_result.get('method_name', 'Greedy')}] "
                f"Total Kill = {greedy_result['max_kill']:.2f} | Schedule = {greedy_result['schedule_gy']}"
            )
            for step in greedy_result.get("trace_steps", []):
                lines.append(f"  {step}")

        self.trace_text.setPlainText("\n".join(lines))

        # Mark both plots dirty and render only the visible tab for fast clicks
        self.last_state = (params, dp_result, greedy_result)
        self.dirty_tabs = {0: True, 1: True}
        self._render_active_tab(self.tabs.currentIndex())

        ms = (time.perf_counter() - t0) * 1000.0
        self.statusBar().showMessage(
            f"{action} #{self.run_count} ({ms:.0f} ms)  |  DP: {dp_kill:.1f}  |  Peak Tox: {max_peak}/{m_max}"
        )


def launch_gui():
    """Launch the PySide6 dashboard."""
    app = QApplication.instance() or QApplication(sys.argv)
    _apply_clean_palette(app)
    window = RadiotherapyGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch_gui()
