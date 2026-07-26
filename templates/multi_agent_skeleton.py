"""SKELETON for a multi-agent team -- copy this file, don't import it in place.

  The human            sets the goal, approves
        |  goals, approvals        ^  results, escalations
        v                          |
  The lead agent        plans and delegates
        |                          ^
        v  (Agent tool)            |
  Sub-agents            each owns one task

Before you fill this in: have you actually earned a second agent? "Most
work that looks like it needs a team of agents actually needs one agent
with five well-designed tools." The honest default is one agent -- see
templates/agent_skeleton.py -- and the burden of proof is on adding more.

Add a second agent only when at least TWO of these four tests are
clearly true (one arguable test is not enough):

  1. Context collision      One agent would need mutually incompatible
                             instructions or knowledge for different
                             parts of the job.
  2. Permission boundary     Two parts of the work require different
                             access rights or different approvers.
  3. Independent parallelism Sub-tasks genuinely don't depend on each
                             other, and latency matters.
  4. Separate ownership      Different teams must own, evaluate, and
                             change different parts on their own schedule.

If you're still here: this file builds a SUPERVISOR pattern (the lead
agent plans, delegates, and judges; sub-agents each own one task and
report back). Of the three multi-agent patterns -- supervisor, pipeline,
peer network -- supervisor gives the cleanest answer to "when this does
something wrong, whose decision was it?" (the lead agent's), which is why
it's the pattern to reach for first.

Every agent you add multiplies the reliability arithmetic against you
(a chain of steps that each succeed 95% of the time succeeds barely a
third of the time at twenty steps) and the governance surface (blast
radius becomes the union of every agent's permissions; a bad handoff is
accepted downstream as trusted input unless you validate it). Add
sub-agents because the four tests say so, not because it mirrors your
org chart or because it sounds more advanced.

To use this skeleton:
  1. Copy this file into multi_agent/.
  2. Define one AgentDefinition per specialist sub-agent below, each with
     its own prompt and its own narrow, action-tier-graded tool list
     (grade every tool in config/action_tiers.py first).
  3. Write the lead agent's system prompt: what to delegate to whom, and
     how to combine the reports.
  4. List every MCP server any sub-agent needs in mcp_server_names.
  5. Rename the file and the name in @register(...) *and* NAME below --
     keep them identical.
  6. Add `from . import your_new_file` to multi_agent/__init__.py.
  7. Add an eval file under evals/cases/ and register it in
     scripts/run_evals.py -- every agent in this repo ships with an eval
     suite, including yours.
"""

from claude_agent_sdk import AgentDefinition

from agents.base import build_agent_options
from agents.registry import register

NAME = "TODO-give-this-team-a-unique-name"

# --------------------------------------------------------------------
# One AgentDefinition per specialist sub-agent. Each one is its own
# CONTEXT (its prompt) and its own TOOLS (its own narrow, graded tool
# list) -- a sub-agent should not be able to see or do more than its one
# task requires, even though it shares a lead agent with the others.
# --------------------------------------------------------------------

TODO_SUBAGENT_ONE = AgentDefinition(
    description="TODO: one sentence -- what does this specialist own?",
    prompt="""\
TODO: this sub-agent's own job description and constraints. Same rule as
      the lead agent's prompt: say what it must never do, and if the
      honest answer is a COMMIT-tier action, that needs a human
      checkpoint, not a sentence here.
""",
    tools=[
        # TODO: e.g. "mcp__erp__get_production_schedule",  # READ
    ],
    mcpServers=[
        # TODO: e.g. "erp", "graph"
    ],
)

TODO_SUBAGENT_TWO = AgentDefinition(
    description="TODO: one sentence -- what does this specialist own?",
    prompt="""\
TODO: this sub-agent's own job description and constraints.
""",
    tools=[
        # TODO
    ],
    mcpServers=[
        # TODO
    ],
)


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt="""\
TODO: You are the lead agent for ... . Given ..., you should:

1. Delegate ... to the "TODO_SUBAGENT_ONE" sub-agent.
2. Delegate ... to the "TODO_SUBAGENT_TWO" sub-agent.
3. Combine both reports into ... for a human to review.

You never call a business tool yourself -- only your sub-agents do.
State explicitly here which actions, if any, your sub-agents may take,
and which are out of bounds for the whole team.
""",
        # Every MCP server any sub-agent above references by short name
        # in its mcpServers list must appear here too.
        mcp_server_names=(
            # TODO
        ),
        # The lead agent's only tool is "Agent" -- delegation. It should
        # not also hold direct business tools; that's what its sub-agents
        # are for.
        base_tools=["Agent"],
        allowed_tools=["Agent"],
        agents={
            "TODO_SUBAGENT_ONE": TODO_SUBAGENT_ONE,
            "TODO_SUBAGENT_TWO": TODO_SUBAGENT_TWO,
        },
        max_turns=30,
    )
