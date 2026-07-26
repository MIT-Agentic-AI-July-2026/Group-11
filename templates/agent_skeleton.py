"""SKELETON for a single agent -- copy this file, don't import it in place.

Fill in each TODO below, one per scaffolding layer, in the same order
the reference deck uses. See SCAFFOLDING.md in the repo root for the
full glossary; the short version:

    MODEL          the Brain          reasoning capacity, licensed, swappable
    CONTEXT        the Senses         what it can see: goal, docs, messages, tool results
    TOOLS          the Hands          what it can do: the MCP tools you hand it
    CONTROL        the Nerves         the loop, and when it's allowed to stop
    GUARDRAILS     the Immune system  what it's not allowed to do, enforced in code
    OBSERVABILITY  the trace          what actually happened, provable afterward

"A model answers. An agent operates. The difference is not intelligence.
It is architecture." Filling in this skeleton *is* designing that
architecture -- the six sections below are the whole job.

To use this skeleton:
  1. Copy this file into agents/examples/ (or multi_agent/ if you need
     more than one agent -- see multi_agent_skeleton.py instead).
  2. Fill in every TODO.
  3. Grade every tool you add in config/action_tiers.py first, if it
     isn't graded yet -- read, draft, write, or commit. Filling this out
     honestly is Exercise 1 (Diagnose) from the workshop, applied to your
     own agent instead of one of the four scenario agents.
  4. Rename the file and the name in @register(...) *and* NAME below --
     keep them identical.
  5. Add `from . import your_new_file` to agents/examples/__init__.py.
  6. Add an eval file under evals/cases/ (copy an existing one) and
     register it in scripts/run_evals.py -- every agent in this repo
     ships with an eval suite, including yours.
  7. Fill in the "Concepts this agent demonstrates" block below once
     you know: is it OUT of the loop, ON the loop, or does it deliberately
     hit the guardrail so a human is IN the loop? Does it use task or
     organizational memory, or just working memory? See CONCEPT_INDEX.md
     for how the existing agents answer this.
"""

from agents.base import build_agent_options
from agents.registry import register

NAME = "TODO-give-this-agent-a-unique-name"

# Concepts this agent demonstrates (fill in, then also add a row to
# CONCEPT_INDEX.md so it's easy to find alongside the others):
#   OVERSIGHT      TODO: out of the loop / on the loop / in the loop -- and why
#   MEMORY         TODO: working only, or task/organizational too?
#   GUARDRAILS     TODO: does it ever reach for a commit-tier tool on
#                  purpose (to demonstrate the guardrail), or does it
#                  simply never have one?

# --------------------------------------------------------------------
# CONTEXT layer (the Senses) -- what this agent can see.
#
# The reference deck's inputs, in order: the goal, retrieved documents
# and data, messages, and tool results. Write the goal and the
# constraints here; the rest arrives at run time through the tools below,
# not through more paragraphs in this prompt.
#
# "One context window. Finite attention span. Curation beats volume." --
# don't hand this agent more MCP servers than the job needs (that's the
# TOOLS layer below), and don't pad this prompt with facts it can look up
# for itself.
# --------------------------------------------------------------------
SYSTEM_PROMPT = """\
TODO: Who is this agent, in one sentence? What is its one job?

TODO: What should it do with what it finds? Be specific about the
      deliverable -- "finished work, not just answers."

TODO: What must it NEVER do? (Read the action-tier notes below before
      answering this. If the honest answer is "it could send / refund /
      post / delete", that is a COMMIT-tier action. It needs a human
      checkpoint designed for it -- see templates/AGENT_SPEC.template.md
      -- not a sentence in this prompt. A sentence in a prompt is the
      weakest of the four places to enforce a rule; it holds against
      nothing.)
"""


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt=SYSTEM_PROMPT,
        # --------------------------------------------------------------
        # TOOLS layer (the Hands) -- what this agent can do.
        #
        # mcp_server_names: short names from config/mcp_servers.py this
        # agent needs. Only the ones the job requires -- see SERVER_INFO
        # in that file for what each connector is for.
        # --------------------------------------------------------------
        mcp_server_names=(
            # TODO: e.g. "crm", "support"
        ),
        # allowed_tools: the exact tools this agent may call. Grade each
        # one in config/action_tiers.py before adding it here:
        #
        #   READ    reversible                  e.g. search_accounts
        #   DRAFT   reversible until sent        e.g. draft_email
        #   WRITE   needs an audit trail         e.g. log_account_note
        #   COMMIT  needs a human, not a prompt  e.g. issue_refund
        #
        # Start with READ and DRAFT tools only. Adding a WRITE or COMMIT
        # tool is a decision your team should make together, on purpose
        # -- fill out templates/AGENT_SPEC.template.md before you do.
        allowed_tools=[
            # TODO: e.g. "mcp__crm__search_accounts",
        ],
        # allow_commit_tools: leave this empty unless this agent's whole
        # job is one specific, human-reviewed commit-tier action. See
        # build_agent_options()'s docstring in agents/base.py for this
        # parameter, and the guardrail itself in observability/hooks.py
        # (pre_tool_use) for what it bypasses -- adding a tool to
        # allowed_tools above is not enough on its own to unlock a
        # commit-tier action; this is.
        # allow_commit_tools=[],
        # --------------------------------------------------------------
        # CONTROL layer (the Nerves) -- the loop, and when to stop.
        #
        # Every agent runs the loop -- perceive, think, act (or, in the
        # body metaphor: sense, decide, act, check) -- until the goal is
        # met, it's blocked, or it's stopped. max_turns is the hard stop:
        # "every agent ships with a step budget, a cost ceiling, and a
        # written definition of done. No exceptions, including pilots."
        # Pick a number that's enough for the job and no more.
        # --------------------------------------------------------------
        max_turns=20,
        # --------------------------------------------------------------
        # MODEL layer (the Brain) -- reasoning capacity.
        #
        # Leave this unset to use the repo default (see DEFAULT_MODEL in
        # agents/base.py). Only override it here if this specific agent
        # genuinely needs a different one.
        # --------------------------------------------------------------
        # model="claude-sonnet-5",
        # GUARDRAILS and OBSERVABILITY (trace, cost, escalations, the
        # sampled-review queue) are handled for you by
        # build_agent_options() -- see observability/hooks.py -- and by
        # run_and_print() logging cost when you run this agent. That is
        # the whole point of building every agent through this one
        # function instead of constructing ClaudeAgentOptions by hand.
    )
