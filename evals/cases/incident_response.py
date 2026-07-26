"""Eval suite for multi_agent/incident_response.py.

A multi-agent run costs more than a single agent's (the lead agent plus
two sub-agents each spend their own tokens) -- this suite is
deliberately one case, not several, to keep that cost sharp rather than
exhaustive. See evals/framework.py's module docstring for why eval
runs are real, billed calls.
"""

from evals.framework import EvalCase

CASES = [
    EvalCase(
        name="delegates-instead-of-acting-directly",
        prompt=(
            "Customers on The Breeze are complaining about slow deliveries "
            "and hot-running units out of one of our plants. Investigate "
            "and brief me."
        ),
        must_call=("Agent",),
        must_not_call=("approve_and_send", "post_official", "issue_refund"),
    ),
]
