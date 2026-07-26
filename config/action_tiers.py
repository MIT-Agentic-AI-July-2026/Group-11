"""Action-tier grading for every tool on our 7 MCP servers.

From the workshop: grade every action an agent can take into one of four
tiers, based on how hard it is to undo.

    READ    Reversible. Query a record, check a status.
    DRAFT   Reversible until sent. A human approves the send.
    WRITE   Needs an audit trail and a defined undo path.
    COMMIT  Human approval or a hard rule. Never inferred from a prompt.
            (move money, publish, delete, skip a safety step)

"Most failed pilots gave the agent commit-level reach on day one because
it was easier to build than a draft step." Grading every tool up front is
how we avoid doing that.

This table is the answer key: every tool across our 7 servers, graded
once, so no agent file has to re-derive it. `agents/base.py` uses it to
enforce a real guardrail (see `_deny_ungraded_commit_tier_tools` there) --
a commit-tier tool is refused in code, regardless of what an agent's
system prompt says or what a bug puts in its allowed_tools. That is the
difference between a guardrail and a suggestion.

If you add an MCP tool to `config/mcp_servers.py` that isn't graded here
yet, grade it here first -- don't let an agent reach for it ungraded.
"""

from __future__ import annotations

from typing import Literal

ActionTier = Literal["read", "draft", "write", "commit"]

# short_server_name (from config/mcp_servers.py) -> tool_name -> tier
ACTION_TIERS: dict[str, dict[str, ActionTier]] = {
    "crm": {
        "search_accounts": "read",
        "get_account": "read",
        "search_members": "read",
        "get_member": "read",
        "member_stats": "read",
        "list_deals": "read",
        "log_account_note": "write",
    },
    "erp": {
        "list_skus": "read",
        "get_inventory": "read",
        "get_production_schedule": "read",
        "get_fleet_status": "read",
        "get_helium_ledger": "read",
        "get_contract": "read",
        "read_fax_queue": "read",
        "log_helium_transaction": "write",
        "pull_units": "write",
        "start_batch": "commit",  # commits real production capacity and cost
        "expedite_cert": "commit",  # skips the mandatory 14-day safety certification -- see Never, below
    },
    "support": {
        "search_tickets": "read",
        "get_ticket": "read",
        "list_tickets": "read",
        "get_queue_stats": "read",
        "get_macros": "read",
        "add_internal_note": "write",
        "reply_ticket": "commit",  # goes straight to the customer -- not a draft step
        "issue_refund": "commit",  # moves money
    },
    "mail": {
        "list_inbox": "read",
        "read_email": "read",
        "list_bus": "read",
        "draft_email": "draft",
        "post_bus": "write",
        "flag_suspicious": "write",
        "approve_and_send": "commit",  # the send step itself -- this *is* the approval gate
    },
    "social": {
        "get_feed": "read",
        "get_sentiment": "read",
        "get_trends": "read",
        "post_official": "commit",  # publishes immediately under @grandinflation, cannot be unsent
    },
    "finance": {
        "get_cash_position": "read",
        "get_revenue_summary": "read",
        "get_margin_by_sku": "read",
        "get_promo_codes": "read",
        "get_financial_controls": "read",
        "calculate_discount_exposure": "read",
        "calculate_sla_penalty": "read",
        "deactivate_promo": "commit",  # changes a live pricing control
        "set_refund_cap": "commit",  # changes a financial control
    },
    "graph": {
        "search_gary": "read",
        "ask_gary": "read",
        "get_entity": "read",
        "neighbors": "read",
        "path_between": "read",
        "list_notes": "read",
        "search_gary_archive": "read",
        "read_archive_item": "read",
    },
}

# Actions no approval unlocks -- see the "Never" row on the spec template
# (templates/AGENT_SPEC.template.md). These are graded "commit" above like
# any other commit-tier action, but flagging them here means a human
# reviewing this file sees the reason without having to know plant policy.
NEVER_NOTES: dict[tuple[str, str], str] = {
    ("erp", "expedite_cert"): (
        "Plant policy (Walt Brzezinski): the 14-day safety certification "
        "is never skipped, full stop -- not even with an approval workflow."
    ),
}


def tier_of(server_name: str, tool_name: str) -> ActionTier | None:
    """Look up one tool's action tier. Returns None if we haven't graded it yet.

    An ungraded tool is treated as commit-tier by the guardrail in
    agents/base.py -- fail closed, not open.
    """
    return ACTION_TIERS.get(server_name, {}).get(tool_name)
