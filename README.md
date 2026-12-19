# Optimal Radiotherapy Fractionation & Organ Toxicity Control using Dynamic Programming

An algorithmic clinical treatment-planning application developed for **SBEG 207: Introduction to Algorithms** (Systems and Biomedical Engineering, Cairo University). The system optimizes daily external-beam radiotherapy (EBRT) dose schedules via **Bottom-Up 2D Dynamic Programming** to maximize cumulative tumor cell kill while strictly respecting healthy Organ-at-Risk (OAR) toxicity ceilings and overnight tissue repair.

## Biomedical Background & Motivation

In radiation oncology, higher daily radiation fractions ($d_t$ in $\text{Gy}$) produce non-linear tumor cell kill under the **Linear-Quadratic (LQ)** model ($\text{Kill}(d) = d(1 + d / (\alpha/\beta)_{\text{tumor}})$), while inflicting acute toxicity $\text{Tox}(d)$ on surrounding healthy Organs-at-Risk (e.g., spinal cord or parotid gland). Between daily sessions, healthy tissue repairs sublethal damage by an overnight recovery rate $R$, provided acute toxicity during irradiation never exceeds the safety ceiling $M_{\max}$.

Because toxicity rises during irradiation and drops overnight via clamped repair, the problem is **not** a static 0/1 Knapsack problem. Myopic **Greedy** heuristics fail in both directions—either overdosing early to trigger forced rest days (Max-Kill Greedy) or under-dosing late when toxicity headroom goes unused (Max-Efficiency Greedy). **Dynamic Programming** exploits overlapping `(session, toxicity)` states to guarantee the globally optimal fractionation regimen.

## Dynamic Programming Formulation

* **State Space:** For session $t \in \{0, \dots, T-1\}$ and pre-session OAR toxicity $s \in \{0, \dots, M_{\max}\}$, $DP[t][s]$ is the maximum remaining tumor kill achievable from session $t$ through $T-1$.
* **Base Case:** $DP[T][s] = 0$ for all $s \in \{0, \dots, M_{\max}\}$.
* **Bottom-Up Recurrence ($t = T - 1$ down to $0$):**

$$DP[t][s] = \max_{k:\; s + \text{Tox}[k] \le M_{\max}} \Bigl(\text{Kill}[k] + DP\bigl[t + 1\bigr]\bigl[\max(0,\; s + \text{Tox}[k] - R)\bigr]\Bigr)$$

* **Backtracking:** Forward $O(T)$ pass starting from $s_0$, reading optimal dose indices $k^* = \text{choice}[t][s]$ and updating $s \leftarrow \max(0, s + \text{Tox}[k^*] - R)$.
* **Complexity:** $\Theta(T \cdot M_{\max} \cdot |\mathcal{D}|)$ time and $\Theta(T \cdot M_{\max})$ space.

## Modular Repository Architecture

```text
radiotherapy_dp/
├── main.py                              # Unified CLI & PySide6 GUI entry point
├── requirements.txt                     # Python dependencies (numpy, matplotlib, PySide6, pytest)
├── README.md                            # External project documentation
├── ROLES.md                             # Internal 6-member unit-topic playbook & contracts
├── src/
│   ├── constants.py                     # Radiobiological defaults, benchmark config & palette
│   ├── contract.py                      # Frozen I/O dataclasses, validator & verified mock fixtures
│   ├── pipeline.py                      # Orchestration facade (solve_dp & compare_dp_vs_greedy)
│   ├── radiobiology.py                  # Linear-Quadratic (LQ) tumor-kill & OAR-toxicity curves
│   ├── greedy_baselines.py              # Max-Kill & Max-Efficiency Greedy comparison solvers
│   ├── dp_solver.py                     # Bottom-up 2D DP tabulation engine
│   ├── backtracking.py                  # O(T) optimal schedule reconstruction & step formatting
│   ├── clinical_presets.py              # Clinical oncology & boundary test presets
│   └── visualizations/
│       ├── dp_heatmap.py                # Annotated 2D DP table heatmap with backtracking arrows
│       └── schedule_chart.py            # Daily dose (Gy) bars & OAR toxicity vs. M_max chart
├── gui/
│   └── app.py                           # Interactive PySide6 desktop GUI application
├── tests/
│   └── test_fractionation.py            # Clinical, edge-case & brute-force stress tests
└── experiments/
    └── parameter_sweeps.py              # Recovery (R), ceiling (M_max) & runtime scaling sweeps
```

## Quick Start & Usage

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the verified 3-day benchmark trace (mock mode):**
   ```bash
   python main.py --mock
   ```

3. **Run the live CLI solver (DP vs. Greedy comparison):**
   ```bash
   python main.py --cli
   ```

4. **Launch the interactive PySide6 Desktop GUI:**
   ```bash
   python main.py --gui
   ```

5. **Run automated clinical, edge-case, and brute-force stress tests:**
   ```bash
   pytest -v
   ```

6. **Generate experimental parameter-sweep figures:**
   ```bash
   python main.py --sweep
   ```
