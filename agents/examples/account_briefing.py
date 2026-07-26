"""Example single agent: a read-only account briefing assistant.

Given a company or Float Club member name, this agent looks them up in
the CRM, checks for any support tickets, and pulls anything Gary recorded
about them, then writes a short briefing.

Every tool this agent can reach is READ-tier (see
``config/action_tiers.py``) -- reversible, nothing to undo. That is a
deliberate choice, not a limitation of the SDK: the account-briefing job
never needed a DRAFT, WRITE, or COMMIT-tier tool, so it doesn't have one.
Even if it did, the commit-tier guardrail in ``agents/base.py`` would
still refuse anything graded "commit" on its own.

Use this file as the starting point for your own single agent -- or, for
a blank fill-in-the-blank version organized by the six scaffolding
layers, copy ``templates/agent_skeleton.py`` instead. To adapt this one:
  1. Copy it to a new file in this folder.
  2. Change SYSTEM_PROMPT to describe the new agent's job (the CONTEXT
     layer).
  3. Change mcp_server_names / allowed_tools to the connectors and
     specific tools it actually needs (the TOOLS layer) -- grade each one
     in config/action_tiers.py first if it isn't graded yet.
  4. Change the name in @register(...) to something unique.
  5. Add `from . import your_new_file` to agents/examples/__init__.py.
"""

from agents.base import build_agent_options
from agents.registry import register

SYSTEM_PROMPT = """\
You are an account-briefing assistant for the Grand Inflation Industries
account management team.

Given a company name or Float Club member name, research it using:
- AirBook CRM: find the account or member record, recent deals, and
  member stats.
- FloatDesk: check for any open or recent support tickets.
- The Gary Graph: pull any institutional history or notes Gary recorded
  about this account, contact, or related people.

Then write a short briefing (under 200 words) that a busy account manager
could read in 30 seconds: who this is, what's currently going on, and
anything that needs their attention.

You are strictly read-only. Never draft or send an email, never issue a
refund, and never post anything publicly -- you don't have those tools,
and you should not ask a human to do them on your behalf either.
"""


@register("account-briefing")
def build():
    return build_agent_options(
        system_prompt=SYSTEM_PROMPT,
        mcp_server_names=("crm", "support", "graph"),
        allowed_tools=[
            # All READ-tier. See config/action_tiers.py.
            "mcp__crm__search_accounts",
            "mcp__crm__get_account",
            "mcp__crm__search_members",
            "mcp__crm__get_member",
            "mcp__crm__member_stats",
            "mcp__crm__list_deals",
            "mcp__support__search_tickets",
            "mcp__support__get_ticket",
            "mcp__graph__search_gary",
            "mcp__graph__ask_gary",
            "mcp__graph__get_entity",
        ],
    )
