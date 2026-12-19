"""O(T) optimal schedule reconstruction and readable step formatting.

Role 3: Walk forward from s0 using choice_table and build the result dict.
"""

from core.contract import compute_next_toxicity


def reconstruct_schedule(params, dp_table, choice_table):
    """Reconstruct the optimal daily regimen from s0 in O(T) time and return a result dict."""
    # TODO (Member 3): Walk t = 0..T-1 reading k = choice_table[t][s], track pre/peak/post tox & trace_steps
    raise NotImplementedError("TODO (Member 3): Implement reconstruct_schedule in core/backtracking.py")


def format_trace(result):
    """Return a clean multi-line string showing the backtracked schedule and total tumor kill."""
    # TODO (Member 3): Join trace_steps with header and total max_kill summary
    raise NotImplementedError("TODO (Member 3): Implement format_trace in core/backtracking.py")
