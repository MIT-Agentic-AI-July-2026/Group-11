"""Example single agent: social listening digest (OUT OF THE LOOP).

Reads The Breeze's feed, sentiment, and trends and writes a short digest
of what's currently being said about Grand Inflation Industries. Meant to
be run on a schedule (every hour, say) with nobody watching each run.

Concepts this agent demonstrates (see CONCEPT_INDEX.md for the full
cross-reference across every agent in this repo):

  MODEL        Repo default (see agents/base.py DEFAULT_MODEL). Nothing
               about this job needs a different one.
  CONTEXT      SYSTEM_PROMPT below is the whole of it -- no memory tier
               is loaded (see MEMORY, below).
  TOOLS        Every tool is READ-tier (config/action_tiers.py):
               get_feed, get_sentiment, get_trends. Three tools, sharply
               scoped -- "few and sharp tools beat one hundred
               overlapping ones."
  CONTROL      max_turns=10 -- this job is a handful of read calls and a
               summary, not an investigation; a much smaller step budget
               than an agent that has to chase down a lead.
  GUARDRAILS   The standard commit-tier guardrail from
               observability/hooks.py is active, exactly like every
               other agent -- it's simply never triggered here, because
               this agent has no reason to reach for anything but reads.
  HOOKS        All five standard hooks fire on every run (PreToolUse,
               PostToolUse, PostToolUseFailure, UserPromptSubmit, Stop) --
               see observability/hooks.py. None of them do anything
               unusual for a read-only agent, which is itself the point:
               the same hooks work whether an agent is trivial or risky.
  MEMORY       Working memory only -- the run's own conversation, thrown
               away when it ends. No task memory (nothing here needs to
               remember a correction across runs) and no organizational
               memory (nothing here depends on a policy fact that isn't
               already live in the tool results).
  OVERSIGHT    OUT OF THE LOOP. "The agent acts and nobody looks unless
               something breaks." Read-tier, internal, high-volume (an
               hourly digest), and fully reversible -- there's nothing
               to undo if a summary is mediocre; just run it again.
  OBSERVABILITY  Trace + cost logged automatically to
               observability/traces/social-listening__*.jsonl and
               observability/costs.jsonl.
  EVALS        evals/cases/social_listening.py

Use this file, not templates/agent_skeleton.py, as the starting point if
your new agent is also going to be read-only and unsupervised.
"""

from agents.base import build_agent_options
from agents.registry import register

NAME = "social-listening"

SYSTEM_PROMPT = """\
You monitor The Breeze (our social feed) for Grand Inflation Industries.

Pull the current feed, overall sentiment, and trending topics, then write
a short digest (under 150 words): what's the mood right now, what's
trending, and is there anything that looks like an emerging complaint
pattern worth a human's attention (not something to act on yourself --
just something to flag).

You are strictly read-only. You have no tool that posts, replies, or
drafts anything -- you are a monitor, not a responder.
"""


@register(NAME)
def build():
    return build_agent_options(
        name=NAME,
        system_prompt=SYSTEM_PROMPT,
        mcp_server_names=("social",),
        allowed_tools=[
            # All READ-tier. See config/action_tiers.py.
            "mcp__social__get_feed",
            "mcp__social__get_sentiment",
            "mcp__social__get_trends",
        ],
        max_turns=10,
    )
