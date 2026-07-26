# Agent spec: _______________________

Fill this out **before** you write a line of the agent's code. This is
Exercise 2 (Specify) from the workshop, applied to your own agent instead
of one of the four scenario agents: "write the guardrails, error
handling, and escalation path for an agent before a vendor writes code."

Every rule needs a number in it. "Approve small exceptions" is not a
rule. "Approve up to $50,000" is a rule.

## Actions

One row per action this agent can take. Grade every action as read,
draft, write, or commit (see `config/action_tiers.py` for the tools we
already graded across our 7 MCP servers).

| Action (what the agent does) | Tier | Hook (which lifecycle point enforces it) | Rule (the deterministic condition, with a number) | Oversight (in / on / out of the loop) |
|---|---|---|---|---|
| _e.g. search_accounts_ | read | -- | -- | out of the loop |
| _e.g. draft_email_ | draft | -- | a human approves the send | in the loop |
| | | | | |
| | | | | |

**On oversight:** pick per action tier, not per agent — the same agent
can be all three across its own toolset. Commit-tier actions and
regulated decisions: in the loop. Write-tier actions at volume, mature
workflows with good telemetry: on the loop. Read-tier and fully
reversible steps: out of the loop is fine.

**If the rule is a dollar threshold** ("refunds above $X escalate"),
don't just write the number in this table — wire it into
`build_agent_options(spend_limits={tool: (amount_field, X)},
escalate_to="named person")`. That makes the number in this row the same
number the code actually checks, instead of two copies that can drift.
See `agents/base.py`'s docstring, or `build-your-agent/` if you'd rather
answer plain questions than edit code.

## Where the hooks go

Ask your vendor which lifecycle points they expose. If the answer is
only the first and the last, you cannot enforce anything. Here's what
**our** vendor — the Claude Agent SDK — exposes today, and how it maps to
the six points from the reference deck:

| Reference deck | Claude Agent SDK event | Notes |
|---|---|---|
| Session start | *(none — closest is `UserPromptSubmit`)* | Fires per user turn, not once per session |
| Pre tool call | `PreToolUse` | The one this repo's commit-tier guardrail uses (see `observability/hooks.py`) |
| Post tool call | `PostToolUse` | Catches hallucinated success — verify the result, don't just trust it |
| On error | `PostToolUseFailure` | Force the escalation ladder here, not an improvised retry |
| Pre response | *(not exposed in this SDK version)* | |
| Session end | *(none — closest is `Stop`)* | Fires when the agent loop stops, not once for the whole session |

The SDK also exposes `SubagentStart` / `SubagentStop` (useful in a
multi-agent team) and `PermissionRequest`, which aren't in the deck's six
but are worth knowing about.

## Escalation ladder

All five rungs, before this agent goes live. Rung 4 needs a named role,
not a shared inbox — "something failed" is not an escalation; "this
customer's address failed validation twice, should I use the billing
address" is.

| Rung | What happens | For this agent |
|---|---|---|
| 1. Retry | Same call, backoff. Transient failures only. | |
| 2. Repair | Fix the input, try again. Bounded attempts. | |
| 3. Fall back | A different tool, a narrower scope, or a degraded-but-correct result. | |
| 4. Escalate | Hand to a **named human**, with the full trace and a specific question. | Named role: _______________ |
| 5. Halt | Stop, release locks, roll back what can be rolled back, record the state. | |

## Never

What is this agent never allowed to do, even with approval? (Every agent
should have at least one entry here. Good examples from the workshop:
never contact a customer in collections, never modify a signed record,
never submit to a regulator, never delete, never skip a mandatory safety
step.)

- _______________________________________________

## Sign-off

- [ ] Every action above has a tier.
- [ ] Every commit-tier action has a hook, a numbered rule, and "in the
      loop" oversight — or it's in `allow_commit_tools` for a documented
      reason (see `agents/base.py`).
- [ ] All five escalation rungs are filled in, and rung 4 names a person.
- [ ] The Never list is not empty.
