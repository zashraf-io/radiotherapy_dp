# Internal 6-Member Team Playbook (`ROLES.md`)

**Project:** Optimal Radiotherapy Fractionation & Organ Toxicity Control using Dynamic Programming  
**Course:** SBEG 207 — Introduction to Algorithms  
**Deadline:** Tuesday, December 22, 2026 at 11:59 PM

## 1. Clean Folder Structure & Pre-Built Foundation

The repository uses a clean 1-level folder structure (`core/`, `ui/`, `tests/`, `experiments/`, `documentation/`) with **plain Python `dict`s** and simple syntax (no custom dataclasses or multi-mode wrappers). Always run scripts from the repo root using `python main.py`, `python -m core.<module>`, or `pytest`.

* **Pre-Built Shared Files (Do NOT Rewrite):**
  * `core/constants.py` — Shared LQ defaults, `EPS = 1e-9`, `BENCHMARK_3DAY_PARAMS`, and `PALETTE`.
  * `core/contract.py` — Plain-dict schema, `validate_params(params)`, `is_dose_feasible()`, `compute_next_toxicity()`, `get_benchmark_params()`, `get_mock_dp_result()`, and `get_mock_greedy_result()`.
  * `main.py`, `requirements.txt`, `README.md`, `.gitignore`, and `documentation/Radiotherapy_DP_IEEE_Report_Template.tex`.

* **1-to-6 Unit-Topic Ownership Matrix (Code = Report Order = Speaker Order)**

| Role & Unit Topic | Exclusive File(s) | Status | Report Section (Exact Order) | Presentation Slot (Exact Order) |
| :--- | :--- | :--- | :--- | :--- |
| **Member 1:** Clinical Model & Greedy | `core/radiobiology.py`, `core/greedy_baselines.py` | **Implemented** | **Sec I:** Biomedical Problem, Related Work, Formal I/O & Why Greedy Fails | **Speaker 1 (0:00–2:00, Slides 1–2)** |
| **Member 2:** Bottom-Up DP Engine | `core/dp_solver.py` | To Do | **Sec II:** DP Formulation (Subproblems, Base Cases, Recurrence, Table Fill) | **Speaker 2 (2:00–4:00, Slides 3–4)** |
| **Member 3:** Backtracking, Heatmap & Proof | `core/backtracking.py`, `ui/dp_heatmap.py` | To Do | **Sec III:** Backtracking Walkthrough, Correctness Proof & Complexity | **Speaker 3 (4:00–6:00, Slides 5–6)** |
| **Member 4:** PySide6 GUI & Dashboard | `ui/gui_app.py`, `ui/schedule_chart.py` (+ GUI screenshot in `README.md`) | To Do | **Sec IV:** Architecture, PySide6 GUI Walkthrough & Error Handling | **Speaker 4 (6:00–8:30, Slide 7 + Live Demo)** |
| **Member 5:** Clinical Presets & Testing | `tests/clinical_presets.py`, `tests/test_fractionation.py` | To Do | **Sec V:** Experiments Part I (Clinical Cases, Edge Cases & Brute-Force) | **Speaker 5 (8:30–10:30, Slides 8–9)** |
| **Member 6:** Sweeps, Scaling & Merge | `experiments/parameter_sweeps.py` (+ Report/Slide/ZIP Merge) | To Do | **Sec VI:** Experiments Part II (Sweeps & Runtime), Limitations & Refs | **Speaker 6 (10:30–12:30, Slides 10–12)** |

## 2. Plain-Dict Contract & 3 Golden Rules

* **`params` dict:** `{"case_name", "T", "M_max", "R", "s0", "doses", "tox", "kill"}`
* **`result` dict:** `{"method_name", "max_kill", "dose_indices", "schedule_gy", "pre_tox", "peak_tox", "post_tox", "trace_steps", "dp_table", "choice_table"}`
* **Rule 1:** `choice_table[t][s]` stores the integer **dose index `k`** (`0 .. len(doses)-1`), never the float Gy value.
* **Rule 2:** Check acute safety `s + tox[k] <= M_max` **before** subtracting overnight recovery `R`.
* **Rule 3:** Use `candidate > best + EPS` (`EPS = 1e-9`) when scanning `k = 0 .. K-1` so ties keep the lower radiation dose (ALARA).

## 3. Verified Ground-Truth Table (`BENCHMARK_3DAY_PARAMS`)

`T=3, M_max=5, R=2, s0=0`, `doses=[0.0, 1.0, 2.0]`, `tox=[0, 3, 5]`, `kill=[0.0, 11.0, 19.0]`:

| Session Row `t` | `s = 0` | `s = 1` | `s = 2` | `s = 3` | `s = 4` | `s = 5` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`t = 0` (Day 1)** | **33.0** (`k=1`) | 30.0 (`k=1`) | 22.0 (`k=0`) | 22.0 (`k=0`) | 19.0 (`k=0`) | 11.0 (`k=0`) |
| **`t = 1` (Day 2)** | 22.0 (`k=1`) | **22.0** (`k=1`) | 19.0 (`k=0`) | 11.0 (`k=0`) | 11.0 (`k=0`) | 0.0 (`k=0`) |
| **`t = 2` (Day 3)** | 19.0 (`k=2`) | 11.0 (`k=1`) | **11.0** (`k=1`) | 0.0 (`k=0`) | 0.0 (`k=0`) | 0.0 (`k=0`) |
| **`t = 3` (Base)** | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

* **DP Optimal Path:** `[1.0, 1.0, 1.0]` Gy -> **`33.0`** total kill.
* **Greedy (Max-Kill & Max-Efficiency):** `[2.0, 0.0, 1.0]` Gy -> **`30.0`** total kill.

## 4. Per-Member Checklist

* **Member 1 (`core/radiobiology.py`, `core/greedy_baselines.py` — Already Implemented):** Review code, run `python -m core.radiobiology` and `python -m core.greedy_baselines`, write **Section I** in `documentation/Radiotherapy_DP_IEEE_Report_Template.tex`, and prepare **Slides 1–2**.
* **Member 2 (`core/dp_solver.py`):** Implement `compute_dp_tables(params)` returning `(dp_table, choice_table)`. Verify it matches `get_mock_dp_result()["dp_table"]` and `["choice_table"]` cell-for-cell. Write **Section II** & **Slides 3–4**.
* **Member 3 (`core/backtracking.py`, `ui/dp_heatmap.py`):** Implement `reconstruct_schedule(params, dp_table, choice_table)`, `format_trace(result)`, and `plot_dp_heatmap(params, result)` (returning a Matplotlib `Figure` without `plt.show()`). Test today using `get_mock_dp_result()`. Write **Section III** & **Slides 5–6**.
* **Member 4 (`ui/gui_app.py`, `ui/schedule_chart.py`, GUI screenshot in `README.md`):** Build the PySide6 `QMainWindow` dashboard embedding `FigureCanvasQTAgg` tabs for `plot_clinical_schedule` and `plot_dp_heatmap`, plus `QMessageBox.critical` on `ValueError`. Test today on `get_mock_dp_result()` & `get_mock_greedy_result()`. Write **Section IV** & lead **Slide 7 + Live Demo**.
* **Member 5 (`tests/clinical_presets.py`, `tests/test_fractionation.py`):** Add >= 4 presets (benchmark, 15-day Spinal Cord OAR, Pediatric tight `M_max`, `R = 0`), implement `solve_brute_force(params)` for `T <= 6`, and write `pytest` tests (clinical presets, edge cases, `ValueError` checks, 50 random brute-force checks). Write **Section V** & **Slides 8–9**.
* **Member 6 (`experiments/parameter_sweeps.py` + Integration):** Sweep `R in 0..5` and `M_max`, plot DP vs. Greedy gain and runtime scaling, export PNGs into `figures_out/`, write **Section VI** & **Slides 10–12**, and compile/merge the final submission ZIP + PDF report + slides before Tuesday 11:00 PM.
