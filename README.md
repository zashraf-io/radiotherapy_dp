# Optimal Radiotherapy Fractionation & Organ Toxicity Control using Dynamic Programming

An algorithmic clinical treatment-planning tool developed for **SBEG 207: Introduction to Algorithms** (Systems and Biomedical Engineering, Cairo University). The system uses **Bottom-Up 2D Dynamic Programming** to optimize daily external-beam radiotherapy (EBRT) dose schedules, maximizing cumulative tumor cell kill while respecting Organ-at-Risk (OAR) acute toxicity ceilings and overnight tissue repair.

## Biomedical Problem & DP Formulation

Higher daily radiation fractions ($d_t$ in $\text{Gy}$) increase non-linear tumor cell kill under the **Linear-Quadratic (LQ)** model, while adding acute toxicity $\text{Tox}[k]$ to nearby healthy Organs-at-Risk (such as the spinal cord or parotid gland). Between sessions, healthy tissue recovers by $R$, provided acute toxicity never exceeds $M_{\max}$.

* **State:** $DP[t][s]$ = maximum remaining tumor kill from session $t \in \{0,\dots,T-1\}$ through $T-1$ starting at toxicity $s \in \{0,\dots,M_{\max}\}$.
* **Base Case:** $DP[T][s] = 0$ for all $s \in \{0,\dots,M_{\max}\}$.
* **Recurrence ($t = T - 1$ down to $0$):**

$$DP[t][s] = \max_{k:\; s + \text{Tox}[k] \le M_{\max}} \Bigl(\text{Kill}[k] + DP\bigl[t + 1\bigr]\bigl[\max(0,\; s + \text{Tox}[k] - R)\bigr]\Bigr)$$

* **Complexity:** $\Theta(T \cdot M_{\max} \cdot |\mathcal{D}|)$ time and $\Theta(T \cdot M_{\max})$ space.

## Project Structure

```text
radiotherapy_dp/
├── main.py                              # Single CLI & GUI entry point
├── core/                                # Shared contracts & core algorithms
│   ├── constants.py                     # Radiobiology constants, benchmark & color palette
│   ├── contract.py                      # Plain-dict schema, validate_params() & mock results
│   ├── radiobiology.py                  # Linear-Quadratic (LQ) tumor-kill & OAR-toxicity builder
│   ├── greedy_baselines.py              # Max-Kill & Max-Efficiency Greedy comparison solvers
│   ├── dp_solver.py                     # Bottom-up 2D DP tabulation engine
│   └── backtracking.py                  # O(T) optimal schedule reconstruction & trace formatter
├── ui/                                  # PySide6 desktop app & Matplotlib charts
│   ├── dp_heatmap.py                    # Annotated 2D DP table heatmap with path arrows
│   ├── schedule_chart.py                # Daily Gy dose bars & OAR toxicity vs. M_max chart
│   └── gui_app.py                       # Interactive PySide6 desktop GUI
├── tests/                               # Clinical scenarios & automated test suite
│   ├── clinical_presets.py              # Clinical oncology & boundary test presets
│   └── test_fractionation.py            # Automated pytest clinical, edge & brute-force tests
├── experiments/                         # Sensitivity sweeps & runtime scaling
│   └── parameter_sweeps.py              # Recovery (R), ceiling (M_max) & runtime sweeps
├── documentation/                       # IEEE 2-column LaTeX report template (Overleaf)
│   └── Radiotherapy_DP_IEEE_Report_Template.tex
├── requirements.txt                     # Python dependencies
├── README.md                            # External project documentation
└── ROLES.md                             # Internal 6-member unit-topic playbook
```

## Desktop GUI Preview

![PySide6 Desktop GUI Dashboard](figures_out/gui_screenshot.png)

## Quick Start

Run all commands from the repository root:

```bash
pip install -r requirements.txt
python main.py                        # Verified 3-day benchmark + live Greedy check
python main.py gui                    # Launch PySide6 desktop GUI
python -m core.radiobiology           # Test LQ radiobiology table generator
python -m core.greedy_baselines       # Run standalone Greedy baselines
pytest -v                             # Run automated unit, edge & stress tests
python main.py sweep                  # Export parameter sweep figures
```
