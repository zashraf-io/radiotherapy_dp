"""Frozen Data Contract, shared validator, and verified mock fixtures.

Pre-built shared contract file. Every module communicates exclusively through
`FractionationParams`, `FractionationResult`, and `validate_params` defined here.

CRITICAL INDEXING CONVENTIONS:
1. `dp_table` has shape `(T + 1) x (M_max + 1)` using 0-indexed sessions `t = 0 .. T - 1`.
   Row `dp_table[T][s] = 0.0` for all `s in 0 .. M_max` is the zero-sessions-left base case.
   `dp_table[0][s0]` equals the maximum cumulative tumor kill `max_kill`.
2. `choice_table` has shape `T x (M_max + 1)`.
   `choice_table[t][s]` stores the integer DOSE OPTION INDEX `k` (`0 <= k < len(doses)`),
   NEVER the raw float dose in Gy. Look up dose Gy via `params.doses[k]`, added toxicity
   via `params.tox[k]`, and tumor kill via `params.kill[k]`.
3. Acute safety ceiling check occurs BEFORE overnight recovery:
   A dose index `k` at pre-session toxicity `s` is feasible iff `s + params.tox[k] <= params.M_max`.
   Post-recovery toxicity entering session `t + 1` is `max(0, s + params.tox[k] - params.R)`.
"""

from dataclasses import asdict, dataclass, field
from typing import Any

from src.constants import BENCHMARK_3DAY_CONFIG


@dataclass
class FractionationParams:
    """Input specification for a radiotherapy fractionation planning instance."""

    T: int
    M_max: int
    R: int
    s0: int
    doses: list[float]
    tox: list[int]
    kill: list[float]
    case_name: str = "Custom Regimen"

    def __getitem__(self, key: str) -> Any:
        """Allow both `params.M_max` and `params['M_max']` access styles seamlessly."""
        return getattr(self, key)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FractionationParams":
        return cls(
            T=int(data["T"]),
            M_max=int(data["M_max"]),
            R=int(data["R"]),
            s0=int(data["s0"]),
            doses=[float(x) for x in data["doses"]],
            tox=[int(x) for x in data["tox"]],
            kill=[float(x) for x in data["kill"]],
            case_name=str(data.get("case_name", "Custom Regimen")),
        )


@dataclass
class FractionationResult:
    """Standardized output container returned by DP and Greedy baseline solvers."""

    method_name: str
    max_kill: float
    dose_indices: list[int]
    schedule_gy: list[float]
    pre_tox: list[int]
    peak_tox: list[int]
    post_tox: list[int]
    trace_steps: list[str] = field(default_factory=list)
    dp_table: list[list[float]] = field(default_factory=list)
    choice_table: list[list[int]] = field(default_factory=list)

    def __getitem__(self, key: str) -> Any:
        """Allow both `result.max_kill` and `result['max_kill']` access styles seamlessly."""
        return getattr(self, key)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_params(params: FractionationParams) -> None:
    """Shared input validator enforcing clinical and mathematical invariants.

    Raises:
        ValueError: With a clear clinical/mathematical message if any invariant fails.
    """
    if not isinstance(params.T, int) or params.T < 1:
        raise ValueError(f"Horizon T must be an integer >= 1 (got {params.T!r}).")
    if not isinstance(params.M_max, int) or params.M_max < 0:
        raise ValueError(f"Safety ceiling M_max must be an integer >= 0 (got {params.M_max!r}).")
    if not isinstance(params.R, int) or params.R < 0:
        raise ValueError(f"Overnight recovery R must be an integer >= 0 (got {params.R!r}).")
    if not isinstance(params.s0, int) or params.s0 < 0 or params.s0 > params.M_max:
        raise ValueError(
            f"Initial toxicity s0 must satisfy 0 <= s0 <= M_max ({params.M_max}), got {params.s0!r}."
        )
    if not params.doses or not (len(params.doses) == len(params.tox) == len(params.kill)):
        raise ValueError(
            "doses, tox, and kill must be non-empty lists of identical length "
            f"(got {len(params.doses)}, {len(params.tox)}, {len(params.kill)})."
        )
    if params.doses[0] != 0.0 or params.tox[0] != 0 or params.kill[0] != 0.0:
        raise ValueError(
            "Option index 0 must represent a rest day: doses[0] == 0.0, tox[0] == 0, kill[0] == 0.0."
        )
    for idx, (d, tx, kl) in enumerate(zip(params.doses, params.tox, params.kill)):
        if d < 0.0 or tx < 0 or kl < 0.0:
            raise ValueError(
                f"Negative value at option index {idx}: dose={d}, tox={tx}, kill={kl}."
            )
        if not isinstance(tx, int):
            raise ValueError(f"tox[{idx}] must be an integer (got {type(tx).__name__}).")


def compute_next_toxicity(current_tox: int, added_tox: int, recovery: int) -> int:
    """Return next-session pre-irradiation OAR toxicity after overnight repair."""
    return max(0, current_tox + added_tox - recovery)


def is_dose_feasible(current_tox: int, added_tox: int, m_max: int) -> bool:
    """Return True iff acute peak toxicity during irradiation does not breach M_max."""
    return (current_tox + added_tox) <= m_max


def get_benchmark_params() -> FractionationParams:
    """Return the canonical 3-day slide benchmark (`T=3, M_max=5, R=2, s0=0`)."""
    return FractionationParams.from_dict(BENCHMARK_3DAY_CONFIG)


def get_mock_result() -> FractionationResult:
    """Return the verified optimal DP result for `BENCHMARK_3DAY_CONFIG`.

    Lets GUI, heatmap, plotting, testing, and sweep modules develop and run
    immediately on Day 1 without waiting for `dp_solver.py` or `backtracking.py`.
    """
    # Mathematically verified 4x6 bottom-up DP table (rows t = 0..3, cols s = 0..5)
    dp_table = [
        [33.0, 30.0, 22.0, 22.0, 19.0, 11.0],  # t = 0 (Session 1)
        [22.0, 22.0, 19.0, 11.0, 11.0, 0.0],   # t = 1 (Session 2)
        [19.0, 11.0, 11.0, 0.0, 0.0, 0.0],     # t = 2 (Session 3)
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],        # t = 3 (Base case: 0 sessions left)
    ]
    # Exact 3x6 choice table storing chosen dose index k in {0, 1, 2} (ALARA tie-breaking)
    choice_table = [
        [1, 1, 0, 0, 0, 0],  # t = 0
        [1, 1, 0, 0, 0, 0],  # t = 1
        [2, 1, 1, 0, 0, 0],  # t = 2
    ]
    trace_steps = [
        "Session 1 (t=0): start_tox=0 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak_tox=3 <= 5 -> recover -2 -> next_tox=1",
        "Session 2 (t=1): start_tox=1 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak_tox=4 <= 5 -> recover -2 -> next_tox=2",
        "Session 3 (t=2): start_tox=2 -> pick idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak_tox=5 <= 5 -> recover -2 -> next_tox=3",
    ]
    return FractionationResult(
        method_name="Dynamic Programming",
        max_kill=33.0,
        dose_indices=[1, 1, 1],
        schedule_gy=[1.0, 1.0, 1.0],
        pre_tox=[0, 1, 2],
        peak_tox=[3, 4, 5],
        post_tox=[1, 2, 3],
        trace_steps=trace_steps,
        dp_table=dp_table,
        choice_table=choice_table,
    )


def get_mock_greedy_result() -> FractionationResult:
    """Return the Greedy counterexample result (`30.0` vs. DP `33.0`) on `BENCHMARK_3DAY_CONFIG`."""
    trace_steps = [
        "Session 1 (t=0): start_tox=0 -> Greedy picks idx=2 (2.0 Gy, +5 tox, +19.0 kill) -> peak_tox=5 <= 5 -> recover -2 -> next_tox=3",
        "Session 2 (t=1): start_tox=3 -> Forced rest idx=0 (0.0 Gy, +0 tox, +0.0 kill) -> peak_tox=3 <= 5 -> recover -2 -> next_tox=1",
        "Session 3 (t=2): start_tox=1 -> Greedy picks idx=1 (1.0 Gy, +3 tox, +11.0 kill) -> peak_tox=4 <= 5 -> recover -2 -> next_tox=2",
    ]
    return FractionationResult(
        method_name="Greedy (Max-Kill / Max-Efficiency)",
        max_kill=30.0,
        dose_indices=[2, 0, 1],
        schedule_gy=[2.0, 0.0, 1.0],
        pre_tox=[0, 3, 1],
        peak_tox=[5, 3, 4],
        post_tox=[3, 1, 2],
        trace_steps=trace_steps,
        dp_table=[],
        choice_table=[],
    )
