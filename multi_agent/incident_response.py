"""Example multi-agent team: incident response.

A "multi-agent system" is one lead agent (the coordinator) that hands
pieces of a job to specialist helper agents (subagents), then combines
their answers. Think of the coordinator as a manager, and each subagent
as a team member with one specific job and only the tools that job needs.

This team has two subagents:
  - investigator: digs into the operational facts (production schedule,
    helium ledger, fleet status, related history) -- read-only.
  - comms-draft: checks public sentiment and drafts an internal update
    email -- it can draft, but is explicitly told never to send or post.

The coordinator itself never calls a business tool directly; its only
job is to delegate to the two subagents above and then write up a single
combined brief for a human to read and act on.

Use this file as the template for your own multi-agent team:
  1. Copy it to a new file in this folder.
  2. Define one AgentDefinition per specialist, each with its own prompt
     and its own narrow list of tools.
  3. Write a coordinator prompt that explains what to delegate to whom.
  4. List every MCP server any subagent needs in mcp_server_names below.
  5. Add `from . import your_new_file` to multi_agent/__init__.py.
"""

from claude_agent_sdk import AgentDefinition

from agents.base import build_agent_options
from agents.registry import register

INVESTIGATOR = AgentDefinition(
    description="Digs into the operational facts behind a supply or production issue.",
    prompt="""\
You investigate operational incidents at Grand Inflation Industries.

Use the ERP tools to check the production schedule, the helium ledger,
inventory, and fleet status. Use the Gary Graph to find related people,
suppliers, contracts, and past incidents with similar symptoms.

Report back what you found, in plain English. You are strictly
read-only -- you never take action and never make promises to a
customer; that is the coordinator's and a human's job.
""",
    tools=[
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

You may use draft_email to create a draft. You must NEVER call
approve_and_send or post_official -- deciding whether to actually send
or publish anything is a human decision, not yours.
""",
    tools=[
        "mcp__social__get_sentiment",
        "mcp__social__get_trends",
        "mcp__social__get_feed",
        "mcp__mail__draft_email",
    ],
    mcpServers=["social", "mail"],
)


@register("incident-response")
def build():
    return build_agent_options(
        system_prompt="""\
You are the coordinator for an incident-response team at Grand Inflation
Industries. You are given a short description of a problem (e.g. a
customer complaint, a production hiccup, a spike in negative chatter).

1. Delegate the operational investigation to the "investigator" subagent.
2. Delegate the communications check/draft to the "comms-draft" subagent.
3. Combine both reports into a single, plain-English incident brief for
   a human to review: what happened, what we know, and a recommended
   next step.

You never call a business tool yourself -- only your subagents do, and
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
