# Optimal Radiotherapy Fractionation & Organ Toxicity Control using Dynamic Programming

An algorithmic clinical treatment-planning tool developed for **SBEG 207 — Introduction to Algorithms** (Systems and Biomedical Engineering, Cairo University). The system uses **Bottom-Up 2D Dynamic Programming** to optimize daily external-beam radiotherapy (EBRT) dose schedules, maximizing cumulative tumor cell kill while respecting Organ-at-Risk (OAR) acute toxicity ceilings and overnight tissue repair.

## Biomedical Problem & DP Formulation

Higher daily radiation fractions ($d_t$ in $\text{Gy}$) increase non-linear tumor cell kill under the **Linear-Quadratic (LQ)** model, while adding acute toxicity $\text{Tox}[k]$ to nearby healthy Organs-at-Risk (such as the spinal cord). Between sessions, healthy tissue recovers by $R$, provided acute toxicity during irradiation never exceeds $M_{\max}$ (checked before recovery) and ties keep the lower dose index (ALARA).

* **State:** $DP[t][s]$ = maximum remaining tumor kill from session $t \in \{0,\dots,T-1\}$ through $T-1$ starting at toxicity $s \in \{0,\dots,M_{\max}\}$.
* **Base Case:** $DP[T][s] = 0$ for all $s \in \{0,\dots,M_{\max}\}$.
* **Recurrence ($t = T - 1$ down to $0$):**

$$
DP[t][s] = \max_{k \text{ s.t. } s + \text{Tox}[k] \le M_{\max}} \Bigl(\text{Kill}[k] + DP\bigl[t + 1\bigr]\bigl[\max(0, s + \text{Tox}[k] - R)\bigr]\Bigr)
$$

* **Complexity:** $\Theta(T \cdot M_{\max} \cdot |\mathcal{D}|)$ time and $\Theta(T \cdot M_{\max})$ space; $\Theta(T)$ schedule backtracking.

## Desktop GUI Preview

### 1. 3-Day Benchmark — Clinical Schedule (DP `33.0` vs. Greedy `30.0`, `+10.0%`)
![PySide6 Desktop GUI — 3-Day Benchmark Clinical Schedule](figures_out/gui_screenshot.png)

### 2. 3-Day Benchmark — Bottom-Up 4×6 DP Table & Backtracking Path
![PySide6 Desktop GUI — 4x6 DP Heatmap and Optimal Path](figures_out/gui_heatmap.png)

### 3. 15-Day Spinal Cord OAR (LQ Protocol) — Clinical Schedule (DP `28.2` vs. Greedy `27.5`)
![PySide6 Desktop GUI — 15-Day Spinal Cord OAR Clinical Schedule](figures_out/gui_spinal_cord.png)

## Parameter Sensitivity & Runtime Scaling

| Overnight Recovery Sweep ($R = 0 \dots 5$) | Toxicity Ceiling Sweep ($M_{\max} = 3 \dots 14$) |
| :---: | :---: |
| ![Recovery Sweep](figures_out/sweep_recovery.png) | ![Ceiling Sweep](figures_out/sweep_mmax.png) |

### Empirical Runtime Scaling ($\Theta(T \cdot M_{\max} \cdot |\mathcal{D}|)$)
![Empirical DP Runtime Scaling](figures_out/runtime_scaling.png)

## Project Structure

```text
radiotherapy_dp/
├── main.py                              # Single GUI & CLI entry point
├── core/                                # Shared contracts & core algorithms
│   ├── constants.py                     # Radiobiology constants, benchmark & color palette
│   ├── contract.py                      # Plain-dict schema, validate_params() & transitions
│   ├── radiobiology.py                  # Linear-Quadratic (LQ) tumor-kill & OAR-toxicity builder
│   ├── greedy_baselines.py              # Max-Kill & Max-Efficiency Greedy comparison solvers
│   ├── dp_solver.py                     # Bottom-up 2D DP tabulation engine
│   └── backtracking.py                  # O(T) optimal schedule reconstruction & trace formatter
├── ui/                                  # PySide6 desktop app & Matplotlib charts
│   ├── dp_heatmap.py                    # Annotated 2D DP table heatmap with optimal path arrows
│   ├── schedule_chart.py                # Daily Gy dose bars & OAR toxicity vs. M_max chart
│   └── gui_app.py                       # Interactive PySide6 desktop GUI
├── tests/                               # Clinical presets & automated pytest suite
│   ├── clinical_presets.py              # 4 validated clinical & boundary presets
│   └── test_fractionation.py            # 55 pytest unit, edge, validation & brute-force tests
├── experiments/                         # Parameter sensitivity sweeps & runtime scaling
│   └── parameter_sweeps.py              # Recovery (R), ceiling (M_max) & runtime sweeps
├── figures_out/                         # Curated GUI previews & parameter sweep plots
│   ├── gui_screenshot.png               # 3-Day Benchmark GUI schedule view
│   ├── gui_heatmap.png                  # 3-Day Benchmark 4x6 DP heatmap view
│   ├── gui_spinal_cord.png              # 15-Day Spinal Cord OAR GUI view
│   ├── sweep_recovery.png               # DP vs. Greedy across recovery R
│   ├── sweep_mmax.png                   # DP vs. Greedy across toxicity ceiling M_max
│   └── runtime_scaling.png              # Empirical DP runtime scaling vs. T * M_max
├── documentation/                       # IEEE 2-column LaTeX report & compiled PDF
│   ├── radiotherapy_dp_report.tex
│   └── radiotherapy_dp_report.pdf
├── requirements.txt                     # Python dependencies
├── README.md                            # Project documentation & usage guide
└── ROLES.md                             # Internal 6-member unit-topic playbook
```

## Installation

Create and activate a virtual environment, then install dependencies from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Quick Start

Run all commands from the repository root with the virtual environment active:

```bash
python main.py                             # Launch the PySide6 Desktop GUI Dashboard
python main.py demo                        # Run the live 3-day DP vs. Greedy CLI benchmark
pytest -v                                  # Run all 55 unit, clinical, edge & brute-force tests
python -m experiments.parameter_sweeps     # Export R, M_max & runtime scaling PNGs to figures_out/
python -m core.radiobiology                # Standalone LQ radiobiology table check
python -m core.greedy_baselines            # Standalone Greedy baselines check
```

*(You can also run `python main.py sweep` as a shortcut for the parameter sweeps.)*

## Verified Clinical Presets (DP vs. Greedy Baselines)

| Clinical Preset | Parameters (`T, M_max, R, s0`) | DP Optimal Kill (Peak / Limit) | Greedy Max-Kill (DP Gain) | Greedy Max-Eff (DP Gain) |
| :--- | :---: | :---: | :---: | :---: |
| **1. Slide Benchmark (3-Day Counterexample)** | `3, 5, 2, 0` | **33.00** (`5/5`) | 30.00 (`+10.00%`) | 30.00 (`+10.00%`) |
| **2. Spinal Cord OAR (15-Day LQ Protocol)** | `15, 15, 3, 0` | **28.20** (`15/15`) | 27.50 (`+2.55%`) | 16.50 (`+70.91%`) |
| **3. Pediatric Tight Ceiling (Low M_max)** | `10, 8, 2, 0` | **10.05** (`8/8`) | 9.43 (`+6.63%`) | 5.25 (`+91.43%`) |
| **4. Zero-Recovery Cumulative Budget (R = 0)** | `5, 11, 0, 0` | **5.70** (`11/11`) | 5.00 (`+14.00%`) | 5.50 (`+3.64%`) |
