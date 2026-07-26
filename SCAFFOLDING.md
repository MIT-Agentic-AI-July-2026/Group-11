# Scaffolding reference

This is the reference card for this repo — the same role "Anatomy of an
AI Agent" and the Day 1 Session 4 scaffolding deck play in class. It uses
the same words on purpose, and it points each concept at the actual file
in this repo that implements it, so the ideas from the session and the
code you're looking at are the same thing.

> A model answers. An agent operates. The difference is not intelligence.
> It is architecture.

## Anatomy of an AI agent

The body metaphor from the reference deck, and where each organ lives in
this repo:

| Organ | What it means | Where it lives here |
|---|---|---|
| **Brain** — the model | Pretrained reasoning. Reads, plans, decides. Weights are frozen. | `DEFAULT_MODEL` / the `model` argument in `agents/base.py` |
| **Senses** — context in | The goal, documents/data, messages, tool results. One context window, finite attention span. | Each agent's `SYSTEM_PROMPT` plus whatever its MCP tools return at run time |
| **Voice** — messages out | What the agent says back. | The `TextBlock` output printed by `run_and_print()` |
| **Memory** — two stores | Working memory (fast, small, wiped after) and long-term memory (notes kept on purpose). Not in the brain — the model stores nothing. | Working: the conversation `query()` holds for one run. Long-term: `memory/task_memory.py` (task tier) and `memory/organizational.py` (organizational tier) — see "Context engineering" below |
| **Nerves** — the agent loop | Sense → decide → act → check. Loops until the goal is met. | The loop `query()` runs internally, bounded by `max_turns` in each agent's `build_agent_options()` call |
| **Hands** — tools that act | What it can do: email/calendar, docs, code/APIs, enterprise systems. Output is finished work, not just answers. | `mcp_server_names` + `allowed_tools` in each agent, sourced from `config/mcp_servers.py` |
| **Gut** — tokens as fuel | What it costs to run. | `observability/costs.py` → `observability/costs.jsonl`, printed live by `run_and_print()` and readable any time with `python -m scripts.show_costs` |
| **Immune system** — the guardrails | Permissions, policies, human checkpoints, audit trail, all wrapped around an approval gate. | The commit-tier `PreToolUse` hook in `observability/hooks.py`, backed by `config/action_tiers.py`; denials are logged to `observability/escalations.jsonl` |

Not every agent needs task or organizational memory — most of ours
don't. `agents/examples/ticket_triage.py` is the one example that loads
task memory (a human-added correction from a previous run), to keep the
demonstration concrete instead of decorative. See CONCEPT_INDEX.md.

## The six layers of scaffolding

"Scaffolding is everything around the model that makes its output
dependable. You buy (or install) the first layer. You are responsible
for the other five."

| Layer | Definition | Where it lives here |
|---|---|---|
| **MODEL** | Reasoning capacity. Licensed, swappable, improving without you. | `model` in `agents/base.py` |
| **CONTEXT** | What the model can see: retrieval, state, prior runs, system of record. | Each agent's `system_prompt` + its MCP tools |
| **TOOLS** | What the model can do: the functions, APIs, and permissions you expose. | `mcp_server_names` / `allowed_tools`, graded in `config/action_tiers.py` |
| **CONTROL** | The loop that decides what happens next: planning, routing, termination. | `max_turns`, and the loop `query()` runs |
| **GUARDRAILS** | What the model is not allowed to do, enforced outside the prompt. | The commit-tier hook in `observability/hooks.py` — a prompt is a suggestion; this is a control |
| **OBSERVABILITY** | Traces, evals, and audit records that let you prove behaviour after the fact. | `observability/` package (trace, cost, escalations, sampled review) + `evals/` (the eval suite) |

Read it bottom-up too: the top layer is the only one your vendor (in our
case, the Claude Agent SDK) improves for you. The five below it are ours,
forever.

## The loop

Two phrasings for the same loop — you'll hear both:

- **Perceive → Think → Act.** Perceive gathers state, Think decides the
  next step (decompose, select, reflect, terminate), Act calls a tool.
  Observe the result, update state, and go again — loop until done,
  blocked, or stopped.
- **Sense → Decide → Act → Check.** Sense reads the situation, Decide
  picks the next step, Act uses a tool, Check reads the result. Loops
  until the goal is met.

"Autonomy is not a setting. It is the number of times the loop runs
without you." `max_turns` in `agents/base.py` is that number, made
explicit and capped, for every agent in this repo.

## Action tiers: read, draft, write, commit

Grade every action an agent can take by how hard it is to undo:

| Tier | Meaning | Example |
|---|---|---|
| **Read** | Reversible. Let the agent run. | Query a record, check a status |
| **Draft** | Reversible until sent. A human approves the send. | Write a reply, stage a change |
| **Write** | Needs an audit trail and a defined undo path. | Update a record, book a slot |
| **Commit** | Human approval or a hard rule. Never inferred from a prompt. | Move money, publish, delete |

Every tool across our 7 MCP servers is graded in
`config/action_tiers.py`. Most agents in this repo (`account_briefing`,
`social_listening`, `ticket_triage`, and the sub-agents in
`incident_response`) are built entirely from Read/Draft/Write-tier tools
and simply never have a Commit-tier tool available. One,
`agents/examples/refund_recommendation.py`, deliberately includes one
(`issue_refund`) so you can watch the guardrail hook in
`observability/hooks.py` refuse it live, regardless of what the system
prompt or `allowed_tools` says — that's the difference between a
guardrail and a suggestion.

Before you add a Write or Commit-tier tool to a new agent, fill out
`templates/AGENT_SPEC.template.md` — it's the one-page spec worksheet
from the workshop, asking for the hook, the numbered rule, the oversight
level, and the escalation path for that action.

When that numbered rule is a genuine dollar threshold — "refunds above
$X escalate, at or under it proceed" — write the number into
`build_agent_options(spend_limits={tool: (amount_field, limit)},
escalate_to="...")` rather than into the system prompt. The check runs in
the same `pre_tool_use` hook as the categorical Commit-tier deny: under
the limit, the call goes through (still queued for sampled review); over
it, denied and escalated to the named person in
`observability/escalations.jsonl`, exactly the way the four-places table
above says a rule should be enforced. `build-your-agent/` asks for this
threshold and that name as two of its six blanks and wires both in for
you.

## Guardrails: four places to enforce a rule

Only one of them is trustworthy.

| Place | What it screens | Strength |
|---|---|---|
| Input | Prompt injection, embedded instructions, out-of-scope requests | Necessary |
| Reasoning | Instructions in the system prompt telling the agent what not to do | Weakest — a prompt is a suggestion, not a control |
| **Action** | Permissions, limits, and approvals enforced in the tool layer, outside the model | **Strongest — the only one that holds under pressure** |
| Output | Policy, tone, disclosure, personal data, hallucinated commitments | Necessary |

"If the only thing stopping the agent is a sentence in the prompt, there
is no guardrail." The commit-tier hook in `observability/hooks.py` is
this repo's Action-layer guardrail — see it actually refuse a live call
in `agents/examples/refund_recommendation.py`.

## Deterministic vs. probabilistic control

"You cannot make a probabilistic system safe with probabilistic
instructions." The model proposes; deterministic code disposes.

| | Probabilistic | Deterministic |
|---|---|---|
| Examples | Instructions in the system prompt. The model checking its own work. A second model reviewing the first. | Code that runs before every tool call. Schema validation that rejects, never coerces. Hard limits on spend, scope, volume, steps. |
| Verdict | Useful. Never sufficient. Fails under novel input. | Same behaviour every time, including under attack. |

Keep all three layers anyway — the prompt makes the agent behave well,
a self-check catches the ordinary case, and the hook is what you'd show a
regulator. Only the hook is a control.

## Where hooks go

A hook is deterministic code that fires at a fixed point in the agent
loop and can rewrite, log, or veto what happens next. "Ask your vendor
which of these six they expose. If the answer is only the first and the
last, you cannot enforce anything." Here's what **our** vendor — the
Claude Agent SDK — exposes today:

| Reference deck's point | SDK event | In this repo (all in `observability/hooks.py`, wired into every agent by `agents/base.py`) |
|---|---|---|
| Session start | *(none — closest is `UserPromptSubmit`)* | Logged to the trace as the run's first line |
| **Pre tool call** | **`PreToolUse`** | **The commit-tier guardrail — deny + log to `observability/escalations.jsonl` — plus logging every attempt to the trace** |
| Post tool call | `PostToolUse` | Logged to the trace; a WRITE-tier call is also queued to `observability/write_actions_for_review.jsonl` (the "on the loop" sampled-review mechanism) |
| On error | `PostToolUseFailure` | Logged to the trace, and escalated (Rung 4) automatically |
| Pre response | *(not exposed in this SDK version)* | |
| Session end | *(none — closest is `Stop`)* | Logged to the trace as the run's last line |

The SDK also exposes `SubagentStart` / `SubagentStop` (relevant to
`multi_agent/`) and `PermissionRequest` — not wired in here, but worth
knowing about if you extend a multi-agent team's observability.

## Oversight design: in / on / out of the loop

Pick per action tier, not per agent — the same agent can be all three
across its own toolset.

| | In the loop | On the loop | Out of the loop |
|---|---|---|---|
| What happens | A human approves each action before it executes | The agent acts; a human reviews samples, exceptions, alerts | The agent acts and nobody looks unless something breaks |
| Fits | Commit-tier actions, regulated decisions, new agents in their first weeks | Write-tier actions at volume, mature workflows with good telemetry | Read-tier actions, fully reversible steps, internal/low-stakes/high-volume |
| Example in this repo | `agents/examples/refund_recommendation.py` | `agents/examples/ticket_triage.py` | `agents/examples/account_briefing.py`, `agents/examples/social_listening.py` |

## Error handling: agents fail like a confident junior hire

Software throws an exception. An agent produces a plausible result and
keeps going. Six failure modes to design against: wrong tool, bad
arguments, hallucinated success, loop without progress, compounding
drift, cascade (one agent's bad output trusted as another's input).

**The escalation ladder** — every agent needs all five rungs specified
before it goes live:

1. **Retry** — same call, backoff. Transient failures only.
2. **Repair** — fix the input, try again. Bounded attempts.
3. **Fall back** — a different tool, a narrower scope, a degraded-but-correct result.
4. **Escalate** — hand to a *named* human, with the full trace and a specific question.
5. **Halt** — stop, release locks, roll back what can be rolled back, record the state.

## One agent, or many?

The honest default is one agent, a sharp tool set, and real
observability. Adding agents is the most expensive way to avoid fixing
your tool interfaces.

**Add a sub-agent only when at least two of these four are clearly true:**

1. **Context collision** — one agent would need mutually incompatible instructions or knowledge for different parts of the job.
2. **Permission boundary** — two parts of the work require different access rights or different approvers.
3. **Independent parallelism** — sub-tasks genuinely don't depend on each other, and latency matters.
4. **Separate ownership** — different teams must own, evaluate, and change different parts on their own schedule.

**Three multi-agent patterns, three different governance problems:**

| Pattern | Shape | Accountability |
|---|---|---|
| **Supervisor** | One agent plans and delegates to specialists, then judges their output. | Clean — the supervisor (lead agent) owns the outcome. |
| **Pipeline** | Fixed sequence; each agent's output is the next one's input. | Per stage — validate at every handoff or it fails quietly. |
| **Peer network** | Agents call each other as needed, no fixed order. | Dissolves — avoid in regulated work. |

`multi_agent/incident_response.py` in this repo is a **supervisor**
pattern: a lead agent that delegates to two sub-agents and judges their
combined output. See that file's docstring for the human → lead agent →
sub-agents diagram this maps to.

**Governance implications** — the same capability, two very different
burdens:

| Dimension | Single agent | Multi-agent |
|---|---|---|
| Accountability | One named owner | Shared unless assigned explicitly |
| Audit | One trace, one context record | Correlated traces, clock skew, lost handoffs |
| Blast radius | Bounded by one agent's permissions | Union of every agent's permissions |
| Failure mode | Visible: it stops or escalates | Silent: a bad handoff is trusted downstream |

## Templates

- `templates/agent_skeleton.py` — copy for a new single agent, organized
  by the six layers above.
- `templates/multi_agent_skeleton.py` — copy for a new multi-agent team,
  with the four tests built in as a checklist.
- `templates/AGENT_SPEC.template.md` — the one-page spec worksheet:
  grade every action, name every hook, fill in all five escalation
  rungs, write down what the agent may never do.

## Eval suite

"Eval suite: a fixed set of cases the agent must pass before any change
to prompt, model, or tools ships. Build the eval suite before the
agent." Every agent in this repo has one under `evals/cases/` — see
`evals/framework.py` for what a case checks (which tools it must call,
which it must never call, what its answer must contain) and
`python -m scripts.run_evals --all` to run every suite. Every case is a
real, billed run, logged to `observability/costs.jsonl` like anything
else.

## Where every concept lands, agent by agent

See **[CONCEPT_INDEX.md](CONCEPT_INDEX.md)** for the full table: which
agent demonstrates which oversight level, which memory tier, and exactly
where in the code each hook, guardrail, and eval lives.

## Build your own agent from this glossary

**[`build-your-agent/`](build-your-agent/)** turns six plain-language
answers (department, goal, boundary, dollar hard limit, escalation
contact, success metric) into a real agent built the way this document
describes: graded tools, the `pre_tool_use` guardrail (with a real
number wired in if there's a dollar limit), an eval suite, and a trace
you can read afterward. `build-your-agent/BUILD_INSTRUCTIONS.md` is the
recipe; it does nothing this glossary doesn't already name.
