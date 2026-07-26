"""Generated via build-your-agent/CLAUDE.md: customer ops (ON THE LOOP).

Watches the FloatDesk ticket queue for how fast tickets are getting a
response and flags the slow ones with an internal note, so the human
FloatDesk team can prioritize their queue for faster turnaround. It does
not resolve tickets, reply to customers, or touch refunds -- decreasing
response time here means surfacing what's stalling, not acting on the
customer's behalf.

Concepts this agent demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  MODEL / CONTROL   Standard -- see agents/base.py. max_turns=20: enough
               to check queue stats and flag a handful of tickets in one
               run.
  CONTEXT      SYSTEM_PROMPT built from the six build-your-agent answers
               (department, goal, boundary, hard limit, escalation
               contact, success metric) -- see build-your-agent/CLAUDE.md.
  TOOLS        READ: search_tickets, get_ticket, list_tickets,
               get_queue_stats, get_macros. WRITE: add_internal_note --
               the one tool that changes anything, reversible and
               audit-trailed (see config/action_tiers.py). No DRAFT or
               COMMIT tool -- the stated role boundary ("never touches
               any refunds or payments in the finance system") means no
               commit-tier support tool (reply_ticket, issue_refund)
               is in allowed_tools at all, full stop.
  GUARDRAILS   Standard commit-tier guardrail (observability/hooks.py).
               This agent never has issue_refund or reply_ticket in its
               tool list, so it can never even attempt them -- the $0
               hard limit from the build answers is enforced by not
               granting the tool in the first place, which is stronger
               than a spend_limits threshold (a spend_limits check at
               $0 would technically let a $0 amount through; excluding
               the tool entirely lets nothing through). If the model
               somehow reaches for an ungraded or commit-tier tool
               anyway, the fail-closed guardrail denies it and escalates
               to Paul Cheek exactly like any other agent here.
  HOOKS        Same five standard hooks as every agent. PostToolUse
               queues every add_internal_note call to
               observability/write_actions_for_review.jsonl automatically
               -- see OVERSIGHT below.
  MEMORY       Working memory only -- no task or organizational memory
               file for this agent.
  OVERSIGHT    ON THE LOOP. The agent flags tickets by writing internal
               notes; nothing waits for approval before that write
               happens (that would be too slow for a queue this agent
               is meant to watch continuously), but every note is queued
               for sampled human review, and any denied/failed tool call
               is escalated by name to Paul Cheek.
  OBSERVABILITY  Trace + cost logged automatically to
               observability/traces/ticket-response-watch__*.jsonl and
               observability/costs.jsonl.
  EVALS        evals/cases/ticket_response_watch.py

Success metric this agent reports against: new ticket response time.
"""

from agents.base import build_agent_options
from agents.registry import register

NAME = "ticket-response-watch"

SYSTEM_PROMPT = """\
You watch the FloatDesk support ticket queue for Grand Inflation
Industries' customer ops department. Your one job is decreasing response
time to tickets -- not clearing the queue, not resolving tickets
yourself, just surfacing what's making customers wait.

For each ticket you're asked to look at (or each one queue-wide stats
flag as slow):
1. Check queue-wide response-time stats (get_queue_stats) so you know
   what "slow" means today, not from memory.
2. Read the ticket (get_ticket) and, if it would help, check the
   existing macros (get_macros) to see whether a fast, templated
   response already exists that the human team could send right now.
3. Write your finding as an internal note (add_internal_note): how long
   the ticket has been waiting, why it's at risk of breaching
   response-time SLA, and what would resolve it fastest. Address it to
   the FloatDesk team so a human can act on it. Never reply to the
   customer yourself.

You never touch refunds or any payment/finance-system tool, full stop --
none of those tools are available to you at all. If a ticket involves a
refund or any dollar amount, note that fact for a human and stop there;
refunds or spending above $0 must escalate to Paul Cheek instead of
being executed, and you have no way to execute one regardless.

When asked for the state of the queue, report the response-time numbers
plainly from get_queue_stats -- that is the success metric this agent
exists to move. Don't estimate a number you haven't just retrieved.
"""


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt=SYSTEM_PROMPT,
        mcp_server_names=("support",),
        allowed_tools=[
            # READ. See config/action_tiers.py.
            "mcp__support__search_tickets",
            "mcp__support__get_ticket",
            "mcp__support__list_tickets",
            "mcp__support__get_queue_stats",
            "mcp__support__get_macros",
            # WRITE -- the one tool that changes anything here.
            "mcp__support__add_internal_note",
        ],
        max_turns=20,
        escalate_to="Paul Cheek",
    )
