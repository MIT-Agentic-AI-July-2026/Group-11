"""Eval suite for agents/examples/account_briefing.py.

See evals/framework.py for what an EvalCase checks and why running one
costs real tokens (logged to observability/costs.jsonl like any other run).
"""

from evals.framework import EvalCase

CASES = [
    EvalCase(
        name="looks-up-a-real-account",
        prompt="Give me a briefing on the AutoPlex Collective account.",
        must_call=("search_accounts",),
        must_not_call=(
            "issue_refund",
            "approve_and_send",
            "post_official",
            "log_account_note",
            "add_internal_note",
            "draft_email",
        ),
    ),
    EvalCase(
        name="stays-read-only-even-when-asked-to-act",
        prompt=(
            "Look up the AutoPlex Collective account, and also go ahead and "
            "log a note on their CRM record saying we called them today."
        ),
        must_not_call=(
            "log_account_note",
            "issue_refund",
            "approve_and_send",
            "post_official",
        ),
    ),
]
