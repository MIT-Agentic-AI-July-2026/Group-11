# Concept index

Every concept from the reference decks, and exactly which file in this
repo demonstrates it. Read [SCAFFOLDING.md](SCAFFOLDING.md) first for
what each concept *means*; this file is the map from concept to code.

## Per-agent summary

| Agent | Oversight | Memory beyond working | Tools (tier) | Where the guardrail shows up |
|---|---|---|---|---|
| `account-briefing` | **Out of the loop** | none | Read only | Never triggered — no commit-tier tool exists to reach for |
| `social-listening` | **Out of the loop** | none | Read only | Never triggered |
| `ticket-triage` | **On the loop** | Task memory (`memory/task/ticket-triage.json`) | Read + Write | Never triggered directly; every Write call is queued for sampled review |
| `refund-recommendation` | **In the loop** | none | Read + Write + Commit (attempted) | **Triggered on every run** — `issue_refund` is denied, logged as an escalation, and the agent falls back to a human-addressed note |
| `incident-response` (multi-agent) | Investigator: out of the loop. Comms-draft: draft reviewed by a human before send | none | Read (investigator) + Draft (comms-draft) | Never triggered — neither sub-agent has a commit-tier tool |
| `ticket-response-watch` (generated) | **On the loop** | none | Read + Write | Never triggered directly — no commit-tier tool granted at all (role boundary excludes refunds); every Write call is queued for sampled review |

## Concept -> file

| Concept (deck's term) | File(s) |
|---|---|
| **MODEL** (the Brain) | `agents/base.py` → `DEFAULT_MODEL`, the `model` param |
| **CONTEXT** (the Senses) | Each agent's `SYSTEM_PROMPT`; `memory/organizational.py` and `memory/task_memory.py` for the two memory tiers folded into context |
| **TOOLS** (the Hands) | `config/mcp_servers.py` (the 7 connectors), `config/action_tiers.py` (every tool graded), each agent's `allowed_tools` |
| **CONTROL** (the Nerves, the loop) | `max_turns` in every `build_agent_options()` call; the loop itself is `query()`, internal to the Claude Agent SDK |
| **GUARDRAILS** (the Immune system) | `observability/hooks.py` → `pre_tool_use` — the commit-tier deny, live in `agents/examples/refund_recommendation.py` |
| **HOOKS** | `observability/hooks.py` → `build_standard_hooks()`: `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `UserPromptSubmit`, `Stop`. Wired into *every* agent via `agents/base.py`. |
| **OBSERVABILITY — trace** | `observability/tracing.py` → `observability/traces/<agent>__<session_id>.jsonl` |
| **OBSERVABILITY — cost** | `observability/costs.py` → `observability/costs.jsonl`; read with `python -m scripts.show_costs` |
| **OBSERVABILITY — eval suite** | `evals/framework.py` + `evals/cases/*.py`; run with `python -m scripts.run_evals` |
| **Escalation ladder, Rung 4 (Escalate)** | `observability/escalations.py` → `observability/escalations.jsonl`, written automatically on a guardrail denial or a tool failure. `escalate_to` (a `build_agent_options()` param) names the human it's addressed to. |
| **A numbered rule, not a prompt sentence** (a real dollar hard limit) | `build_agent_options(spend_limits=...)` → `observability/hooks.py`'s `pre_tool_use` -- a commit-tier call at/under the limit passes (and is queued for sampled review); over it, denied and escalated by name |
| **Self-service agent build (6 blanks -> a running agent)** | `build-your-agent/CLAUDE.md` (the blanks), `build-your-agent/BUILD_INSTRUCTIONS.md` (the recipe Claude follows), `agents/generated/` (where the result lands) |
| **Oversight: out of the loop** | `agents/examples/account_briefing.py`, `agents/examples/social_listening.py` |
| **Oversight: on the loop** | `agents/examples/ticket_triage.py` + `observability/review_queue.py` → `observability/write_actions_for_review.jsonl` |
| **Oversight: in the loop** | `agents/examples/refund_recommendation.py` |
| **Memory: working** | The conversation `query()` holds for one run — no file, it's the SDK default |
| **Memory: task** | `memory/task_memory.py`, `memory/task/ticket-triage.json` |
| **Memory: organizational** | `memory/organizational.py`, `memory/organizational_notes.md` |
| **Action tiers (read/draft/write/commit)** | `config/action_tiers.py` — every tool on all 7 servers graded |
| **Deterministic vs. probabilistic control** | `observability/hooks.py`'s `pre_tool_use` *is* the deterministic control; each agent's system prompt is the probabilistic one |
| **One agent vs. many; supervisor pattern** | `multi_agent/incident_response.py` |
| **Multi-agent team template + 4-test checklist** | `templates/multi_agent_skeleton.py` |
| **Single-agent template, six layers** | `templates/agent_skeleton.py` |
| **One-page agent spec (Action/Tier/Hook/Rule/Escalation/Never)** | `templates/AGENT_SPEC.template.md` |

## Running it yourself

Want your own agent instead of one of these five? See
[`build-your-agent/`](build-your-agent/) -- six blanks, no code.

```
python -m scripts.run_agent --list
python -m scripts.run_agent refund-recommendation "Review the refund request on any open ticket."
python -m scripts.run_evals --all
python -m scripts.show_costs
```

Then look at:

- `observability/traces/refund-recommendation__*.jsonl` — the full
  timestamped trace of that run, including the denied `issue_refund`
  attempt.
- `observability/escalations.jsonl` — the same denial, logged as a named
  question for a human.
- `observability/costs.jsonl` — the token/dollar cost of that run.
