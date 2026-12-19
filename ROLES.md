# Internal 6-Member Team Playbook & Module Contracts (`ROLES.md`)

**Project:** Optimal Radiotherapy Fractionation & Organ Toxicity Control using Dynamic Programming  
**Course:** SBEG 207 — Introduction to Algorithms  
**Hard Deadline:** Tuesday, December 22, 2026 at 11:59 PM

## 1. Pre-Built Foundation vs. Cognitive Unit-Topic Ownership

All shared glue, contracts, and validation are **pre-built** so each teammate owns **one cohesive conceptual unit topic** (balanced by thinking, verification, and presentation continuity—not raw line count) with zero merge conflicts:

* **Pre-Built Shared Foundation (Already Completed — Do NOT Rewrite):**
  * `src/constants.py` — Radiobiology LQ constants, `EPS = 1e-9` ALARA tie-breaker, `BENCHMARK_3DAY_CONFIG`, and shared `PALETTE`.
  * `src/contract.py` — Frozen `FractionationParams` and `FractionationResult` dataclasses, shared `validate_params()`, `compute_next_toxicity()`, `is_dose_feasible()`, `get_benchmark_params()`, verified `get_mock_result()`, and `get_mock_greedy_result()`.
  * `src/pipeline.py` — Orchestration facade (`solve_dp()` and `compare_dp_vs_greedy()`) so GUI, CLI, tests, and sweeps never manually wire M2 and M3 together.
  * `main.py`, `requirements.txt`, `README.md` — Unified entry point, PySide6/Matplotlib dependencies, and external documentation (**Member 4** only drops a final GUI screenshot into `README.md` on Monday).

* **Master 1-to-6 Sequential Unit-Topic Matrix (Code = Report Order = Speaker Order)**

| Role & Unit Topic | Exclusive Python Modules | Report Section (~1 Page, Exact Order) | Presentation Slot (12.5 Min Total, Exact Order) |
| :--- | :--- | :--- | :--- |
| **Member 1:** Clinical Model & Greedy Failure | `src/radiobiology.py`, `src/greedy_baselines.py` | **Sec 1:** Biomedical Problem, Related Work, Formal I/O & Why Greedy Fails | **Speaker 1 (0:00–2:00, Slides 1–2):** Clinical radiotherapy story, LQ model & Greedy 30 vs. 33 failure |
| **Member 2:** Bottom-Up DP Engine | `src/dp_solver.py` | **Sec 2:** DP Formulation (Subproblems, Base Cases, Recurrence & Table Fill) | **Speaker 2 (2:00–4:00, Slides 3–4):** DP recurrence formula & filling the 4x6 bottom-up table |
| **Member 3:** Backtracking, Heatmap & Proof | `src/backtracking.py`, `src/visualizations/dp_heatmap.py` | **Sec 3:** Backtracking Walkthrough, Correctness Proof & Time/Space Complexity | **Speaker 3 (4:00–6:00, Slides 5–6):** Tracing backtracking arrows on the 4x6 table & Big-Theta complexity |
| **Member 4:** PySide6 GUI & Clinical Dashboard | `gui/app.py`, `src/visualizations/schedule_chart.py` (+ GUI screenshot in `README.md`) | **Sec 4:** System Architecture, PySide6 GUI Walkthrough & Input Error Handling | **Speaker 4 (6:00–8:30, Slide 7 + App):** **Live PySide6 GUI Demo** across clinical presets & error checks |
| **Member 5:** Clinical Presets & Verification | `src/clinical_presets.py`, `tests/test_fractionation.py` | **Sec 5:** Experiments Part I (3+ Clinical Cases, Edge Cases & Brute-Force Check) | **Speaker 5 (8:30–10:30, Slides 8–9):** Clinical test case results, edge cases & brute-force stress verification |
| **Member 6:** Sweeps, Scaling & Integration | `experiments/parameter_sweeps.py` (+ Master Report, Slide & ZIP Merge) | **Sec 6:** Experiments Part II (R & M_max Sweeps, Runtime Scaling), Limitations & Refs | **Speaker 6 (10:30–12:30, Slides 10–12):** Parameter sensitivity curves, clinical limitations & closing slide |

## 2. Three Golden Contract Rules (Read Before Coding)

1. **`choice_table[t][s]` Stores the Dose INDEX `k`, NEVER the Raw Gy Float:**  
   If `params.doses = [0.0, 1.5, 3.0]`, valid choices are indices `k in {0, 1, 2}`. Always look up dose Gy via `params.doses[k]`, acute toxicity via `params.tox[k]`, and tumor kill via `params.kill[k]`.
2. **Acute Toxicity Check Happens BEFORE Overnight Recovery:**  
   At session `t` with pre-session toxicity `s`, option `k` is feasible iff `s + params.tox[k] <= params.M_max`. Overnight repair then yields `s_next = max(0, s + params.tox[k] - params.R)`.
3. **Deterministic ALARA Tie-Breaking (`EPS = 1e-9`):**  
   When scanning `k = 0 .. len(doses) - 1` in ascending dose order, update the best value **only if** `candidate_kill > best_kill + EPS`. Ties deterministically keep the lower radiation dose.

## 3. Verified Ground-Truth Reference (`BENCHMARK_3DAY_CONFIG`)

Run `python main.py --mock` to inspect this programmatically verified table (`T = 3, M_max = 5, R = 2, s0 = 0`, `doses = [0.0, 1.0, 2.0]`, `tox = [0, 3, 5]`, `kill = [0.0, 11.0, 19.0]`):

| Session Row `t` | `s = 0` | `s = 1` | `s = 2` | `s = 3` | `s = 4` | `s = 5` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`t = 0` (Day 1)** | **33.0** (`k=1`) | 30.0 (`k=1`) | 22.0 (`k=0`) | 22.0 (`k=0`) | 19.0 (`k=0`) | 11.0 (`k=0`) |
| **`t = 1` (Day 2)** | 22.0 (`k=1`) | **22.0** (`k=1`) | 19.0 (`k=0`) | 11.0 (`k=0`) | 11.0 (`k=0`) | 0.0 (`k=0`) |
| **`t = 2` (Day 3)** | 19.0 (`k=2`) | 11.0 (`k=1`) | **11.0** (`k=1`) | 0.0 (`k=0`) | 0.0 (`k=0`) | 0.0 (`k=0`) |
| **`t = 3` (Base)** | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

* **DP Optimal Backtracked Path (bold cells):** `(t=0, s=0) --k=1--> (t=1, s=1) --k=1--> (t=2, s=2) --k=1--> (t=3, s=3)` giving `schedule_gy = [1.0, 1.0, 1.0]` and **`max_kill = 33.0`**.
* **Greedy Failure (both Max-Kill and Max-Efficiency):** Day 1 picks `k=2` (`2.0 Gy`, kill `19.0`, `peak=5`, `next_tox=3`), Day 2 is forced to rest `k=0` (`0.0 Gy`, `next_tox=1`), Day 3 picks `k=1` (`1.0 Gy`, kill `11.0`, `peak=4`), giving `[2.0, 0.0, 1.0]` and **`max_kill = 30.0`**.

## 4. Detailed Per-Member Engineering Specifications

### Member 1 — Radiobiology Model & Greedy Baselines
* **Files You Own:** `src/radiobiology.py` and `src/greedy_baselines.py`
* **Exact Functions:**
  1. `build_lq_dose_tables(doses_gy, tumor_alpha_beta, oar_alpha_beta, tox_scale) -> tuple[list[int], list[float]]`: Compute `kill = d * (1 + d / tumor_alpha_beta)` and `tox = max(1, int(round(tox_scale * d * (1 + d / oar_alpha_beta))))` for `d > 0` (clamping `>= 1` avoids zero-toxicity "free radiation"), mapping `d == 0.0` to `(0, 0.0)`.
  2. `solve_greedy_max_kill(params) -> FractionationResult`: Call `validate_params(params)`, then at each day `t` pick the feasible index `k` with largest `params.kill[k]`.
  3. `solve_greedy_efficiency(params) -> FractionationResult`: Call `validate_params(params)`, then pick the feasible positive-kill index `k` maximizing `float('inf')` if `tox[k] == 0` else `kill[k] / tox[k]`, falling back to `k = 0` only when no positive dose fits.
* **Key Insight for Section 1:** On LQ presets (`tumor_ab=10, oar_ab=3`), `kill/tox` decreases with dose—so Max-Kill Greedy fails by **over-dosing early** (forced rest days), while Max-Efficiency Greedy fails by **under-dosing late** (leaving unused toxicity headroom on final sessions).
* **Standalone Day-1 Check:** Verify both Greedy functions return `max_kill == 30.0` and `[2.0, 0.0, 1.0]` on `get_benchmark_params()`.
* **Report & Slides:** Write **Section 1** and prepare **Slides 1–2**.

### Member 2 — Bottom-Up 2D DP Tabulation Engine
* **File You Own:** `src/dp_solver.py`
* **Exact Function:**
  1. `compute_dp_tables(params) -> tuple[list[list[float]], list[list[int]]]`: Call `validate_params(params)` (pre-built in `src/contract.py`), allocate `dp_table` `(T + 1) x (M_max + 1)` with base row `t = T` set to `0.0`, and `choice_table` `T x (M_max + 1)`. Fill bottom-up from `t = T - 1` down to `0`, checking `is_dose_feasible`, computing `s_next = compute_next_toxicity`, and updating only when `candidate_kill > best_kill + EPS`.
* **Standalone Day-1 Check:** Assert `compute_dp_tables(get_benchmark_params())` matches `get_mock_result().dp_table` and `choice_table` cell-for-cell.
* **Report & Slides:** Write **Section 2** (Subproblems, Base Cases, Recurrence, Bottom-Up Table Fill) and prepare **Slides 3–4**.

### Member 3 — Backtracking Reconstructor, DP Table Heatmap & Proof
* **Files You Own:** `src/backtracking.py` and `src/visualizations/dp_heatmap.py`
* **Exact Functions:**
  1. `reconstruct_optimal_schedule(params, dp_table, choice_table) -> FractionationResult`: Forward `O(T)` pass from `s = params.s0` reading `k = choice_table[t][s]`, populating `dose_indices`, `schedule_gy`, `pre_tox`, `peak_tox`, `post_tox`, `trace_steps`, and `max_kill = dp_table[0][params.s0]`.
  2. `format_backtracking_report(result) -> str`: Multi-line string summary for CLI and PySide6 GUI trace panel.
  3. `plot_dp_table_heatmap(params, result) -> matplotlib.figure.Figure`: Annotated 2D heatmap highlighting visited `(t, pre_tox[t])` cells and drawing arrows to `(t + 1, post_tox[t])` (never call `plt.show()`).
* **Standalone Day-1 Check:** Test directly on `get_benchmark_params()` and `get_mock_result()` without waiting for Member 2.
* **Report & Slides:** Write **Section 3** (Backtracking Walkthrough, Optimal Substructure Correctness Proof, and $\Theta(T \cdot M_{\max} \cdot |\mathcal{D}|)$ Time / $\Theta(T \cdot M_{\max})$ Space Complexity) and prepare **Slides 5–6**.

### Member 4 — Interactive PySide6 Desktop GUI & Clinical Dashboard
* **Files You Own:** `gui/app.py`, `src/visualizations/schedule_chart.py`, and final GUI screenshot in `README.md`
* **Exact Functions:**
  1. `plot_clinical_schedule(params, dp_result, greedy_result=None) -> matplotlib.figure.Figure`: Two-subplot clinical chart (Top: daily delivered Gy bars for DP vs. Greedy; Bottom: acute `peak_tox` and `post_tox` curves vs. crimson dashed `M_max` ceiling; never call `plt.show()`).
  2. `launch_gui(use_mock_fallback=True) -> None`: Clean **PySide6 (`QMainWindow`)** dashboard with preset `QComboBox`, parameter controls (`T`, `M_max`, `R` slider, `s0`), KPI summary cards (`DP Kill`, `Greedy Kill`, `% Gain`, `Peak OAR Tox / M_max`), `QTabWidget` embedding `FigureCanvasQTAgg` canvases for `plot_clinical_schedule` and `plot_dp_table_heatmap`, scrollable backtracking `QPlainTextEdit`, and `QMessageBox.critical` popup on `ValueError`.
* **Standalone Day-1 Check:** Guide and verify the PySide6 dashboard immediately using `get_mock_result()` and `get_mock_greedy_result()`, then switch to `compare_dp_vs_greedy(params)` on Monday.
* **Report & Slides:** Write **Section 4** (System Architecture, PySide6 GUI Walkthrough, and Error Handling), add a GUI screenshot to `README.md`, and lead **Slide 7 + Live Program Demo**.

### Member 5 — Clinical Scenarios, Edge Tests & Brute-Force Stress Verifier
* **Files You Own:** `src/clinical_presets.py` and `tests/test_fractionation.py`
* **Exact Functions:**
  1. `get_clinical_presets() -> dict[str, FractionationParams]`: Return >= 4 presets (3-Day Slide Benchmark, 15-Session Spinal Cord OAR Case, Pediatric Tight-Ceiling Case, and Zero-Recovery $R = 0$ Case).
  2. `solve_brute_force_reference(params) -> float`: Recursive $O(|\mathcal{D}|^T)$ exhaustive oracle for $T \le 6$ (also include a commented copy in the final submission for Rubric Section 2.b optional stress-testing credit).
  3. `pytest` suite testing: 3+ clinical presets, boundary edge cases (`M_max = 0`, `s0 = M_max`, `R = 0`, `R >= max(tox)`), invalid inputs raising `ValueError` via `validate_params`, and 50 randomized `T <= 5` stress runs asserting `abs(dp_kill - brute_force_kill) < 1e-6`.
* **Report & Slides:** Write **Section 5** (Experimental Analysis Part I: Clinical Test Cases, Edge Cases & Stress Verification Table) and prepare **Slides 8–9**.

### Member 6 — Parameter Sweeps, Empirical Scaling & Final Integration
* **Files You Own:** `experiments/parameter_sweeps.py` (+ Master Report PDF, Slide Deck & Classroom ZIP Packaging)
* **Exact Function:**
  1. `run_all_sweeps(output_dir=Path("figures_out")) -> None`: Call `compare_dp_vs_greedy` across recovery rates $R \in \{0, 1, 2, 3, 4, 5\}$ and ceilings $M_{\max}$ to plot DP vs. Greedy tumor kill gain, plus an empirical runtime plot confirming linear scaling in $T$ and $M_{\max}$.
* **Integration Duties:** Set up the shared 6-page report document and 12-slide template early, assemble Sections `1..6` and Slides `1..12` in numerical order on Monday night, and package the Google Classroom submission (`code.zip`, `Report.pdf`, `Presentation.pdf`, `README.md`) before Tuesday 11:00 PM.
* **Report & Slides:** Write **Section 6** (Experimental Analysis Part II: Parameter Sensitivity & Runtime Plots, Discussion & Clinical Limitations, and References) and prepare **Slides 10–12** (ending with a clean *"Thank You — Any Questions?"* slide).

## 5. Parallel Git Workflow (Zero Conflicts)

1. Push this initial scaffold to `main`.
2. Each member creates one branch (`feat/m1-radiobiology-greedy`, `feat/m2-dp-solver`, `feat/m3-backtrack-heatmap`, `feat/m4-pyside6-gui`, `feat/m5-presets-tests`, `feat/m6-sweeps`).
3. Because no two members edit the same `.py` file, all 6 pull requests merge cleanly into `main` on Monday afternoon before running `pytest -v` and `python main.py --gui`.
