"""Example single agent: a read-only account briefing assistant.

Given a company or Float Club member name, this agent looks them up in
the CRM, checks for any support tickets, and pulls anything Gary recorded
about them, then writes a short briefing.

Concepts this agent demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  MODEL / CONTEXT / TOOLS / CONTROL   Standard -- see agents/base.py.
  GUARDRAILS  Every tool it can reach is READ-tier (config/action_tiers.py)
              -- reversible, nothing to undo. That's a deliberate choice,
              not a limitation: this job never needed a DRAFT/WRITE/COMMIT
              tool, so it doesn't have one. The commit-tier guardrail in
              observability/hooks.py would refuse one anyway.
  HOOKS       All five standard hooks are active (observability/hooks.py)
              even though this agent never trips the guardrail or
              write-review paths in normal operation -- they're wired in
              by build_agent_options(), not opted into per agent.
  MEMORY      Working memory only (the run's own conversation). No task
              or organizational memory -- this job doesn't need either.
  OVERSIGHT   OUT OF THE LOOP. Read-tier, internal, and this account
              manager can always re-run it -- nobody needs to review a
              lookup before it happens.
  OBSERVABILITY  Trace + cost logged automatically; see
                 observability/traces/ and observability/costs.jsonl
                 after a run.
  EVALS       evals/cases/account_briefing.py

Use this file as the starting point for your own single agent -- or, for
a blank fill-in-the-blank version organized by the six scaffolding
layers, copy ``templates/agent_skeleton.py`` instead. To adapt this one:
  1. Copy it to a new file in this folder.
  2. Change SYSTEM_PROMPT to describe the new agent's job (the CONTEXT
     layer).
  3. Change mcp_server_names / allowed_tools to the connectors and
     specific tools it actually needs (the TOOLS layer) -- grade each one
     in config/action_tiers.py first if it isn't graded yet.
  4. Change the name in @register(...) *and* the ``name=`` passed to
     build_agent_options() to something unique -- keep them identical.
  5. Add `from . import your_new_file` to agents/examples/__init__.py.
  6. Add an eval file for it under evals/cases/ (see
     evals/cases/account_briefing.py for the pattern) and register it in
     scripts/run_evals.py.
"""

from agents.base import build_agent_options
from agents.registry import register

NAME = "account-briefing"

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


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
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
