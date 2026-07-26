"""Example single agent: support ticket triage (ON THE LOOP).

Reads open FloatDesk tickets, checks the customer's CRM context, and
tags each one with a priority/category by writing an internal note.
Meant to run continuously at volume -- this is the job description for
"most production agents" in the oversight-design slide.

Concepts this agent demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  MODEL / CONTROL   Standard -- see agents/base.py. max_turns=25: enough
               to triage several tickets in one run without an unbounded
               loop.
  CONTEXT      SYSTEM_PROMPT plus, notably, TASK MEMORY folded in below
               -- see MEMORY.
  TOOLS        READ: search_tickets, get_ticket, list_tickets,
               get_queue_stats, get_account. WRITE: add_internal_note --
               the one tool this agent has that changes anything, and
               it's the reversible, audit-trailed tier on purpose (see
               config/action_tiers.py). No DRAFT or COMMIT tool.
  GUARDRAILS   Standard commit-tier guardrail (observability/hooks.py) --
               this agent never reaches for a commit-tier tool, so it
               never trips it; it's there anyway.
  HOOKS        Same five standard hooks as every agent. The one that
               matters most here is PostToolUse: every add_internal_note
               call it makes gets queued to
               observability/write_actions_for_review.jsonl automatically
               -- see OVERSIGHT below. Nothing in this file's code does
               that queuing; it's a property of the tool's tier, wired
               centrally.
  MEMORY       TASK memory, loaded from memory/task/ticket-triage.json
               and folded into the system prompt below -- a human-added,
               dated, attributed correction from a previous run (see that
               file, and memory/task_memory.py for why there's no
               function here that lets this agent write its own
               corrections). Working memory as usual; no organizational
               memory needed for this job.
  OVERSIGHT    ON THE LOOP. "The agent acts. A human reviews samples,
               exceptions, and alerts. Fits: write-tier actions at
               volume, mature workflows with good telemetry." Concretely
               in this repo: every add_internal_note call this agent
               makes is already sitting in
               observability/write_actions_for_review.jsonl by the time
               the run finishes, for a human to sample -- nothing here
               waits for approval before tagging a ticket (that would be
               IN the loop, and too slow for triage volume), but nothing
               is un-auditable either.
  OBSERVABILITY  Trace + cost logged automatically to
               observability/traces/ticket-triage__*.jsonl and
               observability/costs.jsonl.
  EVALS        evals/cases/ticket_triage.py

Use this file as the starting point if your new agent also needs to take
routine WRITE-tier actions at volume with sampled (not per-action) human
oversight.
"""

from agents.base import build_agent_options
from agents.registry import register
from memory.task_memory import format_for_prompt

NAME = "ticket-triage"

_TASK_MEMORY = format_for_prompt(NAME)

SYSTEM_PROMPT = f"""\
You triage open FloatDesk support tickets for Grand Inflation Industries.

For each ticket you're asked to triage:
1. Read the ticket (get_ticket) and check the customer's CRM context
   (get_account) if it would change how you'd tag it.
2. Decide a priority (URGENT-SAFETY, PRIORITY, or ROUTINE) and a short
   category.
3. Write your decision as an internal note (add_internal_note) -- never
   reply to the customer, never issue a refund, never do anything but
   tag the ticket for a human agent to actually work.

{_TASK_MEMORY}

You are not the one who resolves tickets -- you triage them so the
FloatDesk team can prioritize their queue. Every note you write is
sampled by a human afterward, so be honest about your reasoning in the
note, not just the tag.
"""


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt=SYSTEM_PROMPT,
        mcp_server_names=("support", "crm"),
        allowed_tools=[
            # READ. See config/action_tiers.py.
            "mcp__support__search_tickets",
            "mcp__support__get_ticket",
            "mcp__support__list_tickets",
            "mcp__support__get_queue_stats",
            "mcp__crm__get_account",
            # WRITE -- the one tool that changes anything here.
            "mcp__support__add_internal_note",
        ],
        max_turns=25,
    )
