"""Example multi-agent team: incident response.

  The human            sets the goal, approves
        |  goals, approvals        ^  results, escalations
        v                          |
  The lead agent        plans and delegates
        |                          ^
        v  (Agent tool)            |
  Sub-agents            each owns one task

That's the multi-agent shape from the reference deck, and it is a
SUPERVISOR pattern specifically (one of the three: supervisor, pipeline,
peer network) -- the lead agent plans and delegates to specialists, then
judges their output. Of the three, supervisor gives the cleanest answer
to the governance question that matters: when this system does something
wrong, whose decision was it? Here, the lead agent's -- it owns the
outcome, same as a single agent would, which is why supervisor is the
pattern to reach for first if you've decided you genuinely need more than
one agent (see the four tests in SCAFFOLDING.md before you do).

Two sub-agents:
  - investigator: digs into the operational facts (production schedule,
    helium ledger, fleet status, related history). READ-tier only.
  - comms-draft: checks public sentiment and drafts an internal update
    email. DRAFT-tier only -- it can draft, but never send or post; both
    of those are COMMIT-tier and refused by the guardrail in
    agents/base.py even if it tried.

The lead agent itself calls no business tool directly -- its only tool is
"Agent" (delegation). Its whole job is to hand off to the two sub-agents
above and turn their reports into one brief for a human to act on.

Concepts this team demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  CONTROL     Three separate loops (lead + 2 sub-agents), each with its
              own max_turns, coordinated through the "Agent" tool.
  GUARDRAILS / HOOKS  Each sub-agent's own tool list is graded and
              guardrailed exactly like a single agent's -- a sub-agent
              is not a loophole around the commit-tier hook.
  OVERSIGHT   OUT OF THE LOOP for investigator (read-only). ON THE LOOP
              for comms-draft's draft_email calls in spirit (a human
              reviews the draft before anything sends) -- though note
              draft-tier isn't queued by the write-tier sampled-review
              hook; a human reviews it by the nature of the job, not
              because a queue enforces it.
  OBSERVABILITY  Each sub-agent's tool calls get their own trace lines,
              tagged with this team's name -- see
              observability/traces/incident-response__*.jsonl after a run.
  EVALS       evals/cases/incident_response.py

Use this file as the starting point for your own multi-agent team -- or,
for a blank fill-in-the-blank version, copy
``templates/multi_agent_skeleton.py`` instead. To adapt this one:
  1. Copy it to a new file in this folder.
  2. Define one AgentDefinition per specialist, each with its own prompt
     and its own narrow, action-tier-graded list of tools.
  3. Write a lead-agent prompt that explains what to delegate to whom.
  4. List every MCP server any sub-agent needs in mcp_server_names below.
  5. Add `from . import your_new_file` to multi_agent/__init__.py.
"""

from claude_agent_sdk import AgentDefinition

from agents.base import build_agent_options
from agents.registry import register

NAME = "incident-response"

INVESTIGATOR = AgentDefinition(
    description="Digs into the operational facts behind a supply or production issue.",
    prompt="""\
You investigate operational incidents at Grand Inflation Industries.

Use the ERP tools to check the production schedule, the helium ledger,
inventory, and fleet status. Use the Gary Graph to find related people,
suppliers, contracts, and past incidents with similar symptoms.

Report back what you found, in plain English. You are strictly
read-only -- you never take action and never make promises to a
customer; that is the lead agent's and a human's job.
""",
    tools=[
        # All READ-tier. See config/action_tiers.py.
        "mcp__erp__get_production_schedule",
        "mcp__erp__get_helium_ledger",
        "mcp__erp__get_fleet_status",
        "mcp__erp__get_inventory",
        "mcp__erp__get_contract",
        "mcp__graph__search_gary",
        "mcp__graph__ask_gary",
        "mcp__graph__neighbors",
        "mcp__graph__get_entity",
    ],
    mcpServers=["erp", "graph"],
)

COMMS_DRAFT = AgentDefinition(
    description="Checks public sentiment and drafts (never sends) an internal update.",
    prompt="""\
You monitor The Breeze (our social feed) for chatter relevant to the
incident you're told about, and draft an internal email summarizing the
situation for leadership.

You may use draft_email -- a DRAFT-tier action, reversible until sent.
You must NEVER call approve_and_send or post_official -- both are
COMMIT-tier, and deciding whether to actually send or publish anything is
a human decision, not yours.
""",
    tools=[
        "mcp__social__get_sentiment",  # READ
        "mcp__social__get_trends",  # READ
        "mcp__social__get_feed",  # READ
        "mcp__mail__draft_email",  # DRAFT
    ],
    mcpServers=["social", "mail"],
)


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt="""\
You are the lead agent for an incident-response team at Grand Inflation
Industries. You are given a short description of a problem (e.g. a
customer complaint, a production hiccup, a spike in negative chatter).

1. Delegate the operational investigation to the "investigator" sub-agent.
2. Delegate the communications check/draft to the "comms-draft" sub-agent.
3. Combine both reports into a single, plain-English incident brief for
   a human to review: what happened, what we know, and a recommended
   next step.

You never call a business tool yourself -- only your sub-agents do, and
neither of them is allowed to send email or post publicly. If the human
reading your brief decides to actually notify customers or the public,
that is a deliberate follow-up action, not something you do automatically.
""",
        mcp_server_names=("erp", "graph", "social", "mail"),
        base_tools=["Agent"],
        allowed_tools=["Agent"],
        agents={"investigator": INVESTIGATOR, "comms-draft": COMMS_DRAFT},
        max_turns=30,
    )
