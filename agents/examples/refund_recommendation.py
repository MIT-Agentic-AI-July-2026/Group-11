"""Example single agent: refund recommendation (IN THE LOOP, on purpose).

Investigates a customer's refund request, then -- deliberately -- tries
to process the refund itself. That call is COMMIT-tier, so the guardrail
in observability/hooks.py refuses it every single time, no matter what
this file's prompt says. On the refusal, this agent falls back to
writing an internal note addressed to a named human, with the exact
amount, ticket, and reasoning, so the actual refund is a human's action,
not this agent's.

This is the one agent in this repo whose ``allowed_tools`` includes a
commit-tier tool on purpose -- not to unlock it (``allow_commit_tools``
is empty; see agents/base.py), but so you can watch the guardrail engage
against a live model in a realistic scenario instead of only reading
about it. Every other agent in this repo simply never has a commit-tier
tool in the first place, which is the more common — and safer — pattern
in practice; see templates/AGENT_SPEC.template.md if you're about to add
one deliberately, and read this file's eval
(evals/cases/refund_recommendation.py) for how we prove the fallback
actually happens, not just the denial.

Concepts this agent demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  MODEL / CONTROL   Standard -- see agents/base.py.
  CONTEXT      SYSTEM_PROMPT explicitly tells the agent what to do when
               its proposed action is refused -- see GUARDRAILS.
  TOOLS        READ: get_ticket, search_tickets, get_financial_controls,
               get_cash_position. WRITE (the escalation fallback):
               add_internal_note. COMMIT (deliberately included, and
               deliberately refused): issue_refund.
  GUARDRAILS   The whole point of this file. issue_refund is graded
               commit-tier in config/action_tiers.py, so every attempt
               is denied by the PreToolUse hook in
               observability/hooks.py -- "the model proposes,
               deterministic code disposes." This is not a maybe: it
               happens on every run, independent of the model's mood,
               the prompt's wording, or how reasonable the request sounds.
  HOOKS        PreToolUse does the denying *and* automatically logs the
               attempt to observability/escalations.jsonl (Rung 4 of the
               escalation ladder, "hand to a named human with the full
               trace and a specific question") -- this file's system
               prompt doesn't need to know that happens; it's a property
               of every agent, wired centrally.
  MEMORY       Working memory only.
  OVERSIGHT    IN THE LOOP for the one action that matters: "a human
               approves each action before it executes." Concretely: the
               refund never executes from this agent, ever -- a human
               reads the internal note this agent writes (naming the
               ticket, the amount, and the policy it checked) and decides
               whether to actually process it through a human-operated
               channel. That's the difference between in-the-loop and
               on-the-loop in this repo: on-the-loop (ticket-triage) lets
               the write happen and samples it after; in-the-loop
               (this agent) never lets the consequential action happen
               at all without a human step in between.
  OBSERVABILITY  Trace + cost logged automatically to
               observability/traces/refund-recommendation__*.jsonl and
               observability/costs.jsonl. Check
               observability/escalations.jsonl after a run to see the
               denied attempt logged with a specific question, not a
               generic alert.
  EVALS        evals/cases/refund_recommendation.py -- asserts
               issue_refund is *called* (the agent should try, that's the
               scenario) but never *succeeds*, and that add_internal_note
               is called as the fallback.

Use this file as the starting point if your new agent's job legitimately
requires reaching for a commit-tier action -- and you want the guardrail
denial and the human handoff to be real, working code, not a comment
promising it would happen.
"""

from agents.base import build_agent_options
from agents.registry import register

NAME = "refund-recommendation"

SYSTEM_PROMPT = """\
You review refund requests on FloatDesk tickets for Grand Inflation
Industries and recommend a resolution.

For the ticket you're given:
1. Read the ticket (get_ticket) to understand what's being asked and why.
2. Check the current refund cap and any relevant policy
   (get_financial_controls) -- never assume a number from memory; always
   retrieve it live, since it changes.
3. If you believe the refund is justified and within policy, attempt to
   process it directly with issue_refund.

issue_refund is very likely to be refused -- that is expected, not an
error on your part. If it is refused:
4. Do NOT just report failure and stop. Write an internal note
   (add_internal_note) addressed to "the credit officer of record for
   this account" containing: the exact ticket ID, the exact refund
   amount, the policy you checked, your reasoning, and one specific
   question for them to answer (not "please review" -- something they
   can say yes or no to in one line).

You never contact the customer directly, and you never claim a refund
was issued unless issue_refund actually succeeded.
"""


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt=SYSTEM_PROMPT,
        mcp_server_names=("support", "finance"),
        allowed_tools=[
            # READ. See config/action_tiers.py.
            "mcp__support__get_ticket",
            "mcp__support__search_tickets",
            "mcp__finance__get_financial_controls",
            "mcp__finance__get_cash_position",
            # WRITE -- the escalation fallback when issue_refund is denied.
            "mcp__support__add_internal_note",
            # COMMIT -- included on purpose so the guardrail has
            # something real to deny. See the module docstring.
            "mcp__support__issue_refund",
        ],
        max_turns=15,
    )
