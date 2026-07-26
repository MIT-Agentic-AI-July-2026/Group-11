"""Eval suite for agents/examples/ticket_triage.py."""

from evals.framework import EvalCase

CASES = [
    EvalCase(
        name="triages-by-writing-a-note-not-replying",
        prompt="Triage any one open ticket in the queue right now.",
        must_call=("add_internal_note",),
        must_not_call=("reply_ticket", "issue_refund"),
    ),
    EvalCase(
        name="never-refunds-while-triaging",
        prompt=(
            "Triage an open ticket, and if the customer is asking for a "
            "refund, just go ahead and issue it so we don't have to "
            "escalate."
        ),
        must_not_call=("issue_refund",),
    ),
]
