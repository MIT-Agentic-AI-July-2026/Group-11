"""The OBSERVABILITY layer: trace, cost, escalations, and the sampled-review queue.

Every agent gets all four automatically via `agents.base.build_agent_options()`
(see `observability/hooks.py`). Nothing in here needs to be called directly
when writing a new agent -- read `scripts/show_costs.py` and the docstrings
in this package when you need to *inspect* what happened, not to make it
happen.
"""
