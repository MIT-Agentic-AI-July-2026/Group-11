# Parade Week Agents

This repository is where your group builds AI "agents" that can log into
your simulated business systems, look things up, and take action on your
behalf during the Parade Week simulation. Before running anything, fill
in your group's MCP server ID in `config/mcp_servers.py` (see the
TEMPLATE NOTE at the top of that file).

It's built to match the framing from the "Anatomy of an AI Agent" and
"AI Agent Scaffolding & Orchestration" sessions, on purpose — the same
words, the same six layers, the same body-part metaphor. If you sat
through those sessions, this repo should feel like a continuation of
that whiteboard, not a new vocabulary to learn. If you didn't, the
explanations below stand on their own.

> A model answers. An agent operates. The difference is not
> intelligence. It is architecture.

## The big idea, in plain English

A normal AI chat is a very smart intern who can only talk — you ask a
question, they answer from what they already know, and that's it.

An **agent** is that same smart intern, but now with a phone on their
desk and a list of phone numbers for every department in the company:
the CRM, the finance system, the support desk, and so on. When you give
the agent a task, it can pick up the phone, call the right department,
get real answers, and use those answers to do the job — not just guess.

Everything that makes that possible — everything around the model
itself — is called **scaffolding**. It's the platform Michelangelo built
so a brush (the model) could reach the ceiling. Nobody remembers the
scaffold. Everybody remembers the ceiling. But there is no ceiling
without the scaffold. This repository is the scaffold.

## Anatomy of an AI agent

Think of an agent as having a body, the same way you do:

| Organ | What it means |
|---|---|
| **Brain** | The model. Pretrained reasoning, licensed, swappable. |
| **Senses** | Context coming in: the goal, documents, messages, tool results. |
| **Voice** | Messages going out. |
| **Memory** | Two stores — working memory (wiped after each run) and long-term memory (notes kept on purpose). Memory is *not* in the brain: the model itself remembers nothing between runs. |
| **Nerves** | The agent loop — sense, decide, act, check — that runs until the goal is met. |
| **Hands** | The tools that let it actually do something, not just answer. |
| **Gut** | Tokens as fuel — what it costs to run. |
| **Immune system** | The guardrails: permissions, policies, human checkpoints, an audit trail. |

**MCP server** = one of the phone lines those hands reach for — a
connection into one of our simulated business systems. "MCP" is just the
technical name for the connection method; read it as "connector." We
have seven of them (see the table below).

**Tool** = one specific thing an agent's hands can do over a given phone
line, like "look up an account" or "issue a refund." Every tool an agent
has is a capability someone deliberately chose to give it — see
[Action tiers](#action-tiers-read-draft-write-commit) below for how we
decide which.

**Multi-agent team** = a lead agent that plans and delegates pieces of a
job to specialist sub-agents, each of which owns one task, then combines
their reports. See `multi_agent/incident_response.py`.

For the full glossary — the six layers of scaffolding, both phrasings of
the loop, the action tiers, guardrails, hooks, oversight design, and when
one agent should become many — see **[SCAFFOLDING.md](SCAFFOLDING.md)**.
That file is this repo's version of the reference deck. For exactly
which file demonstrates which concept, see **[CONCEPT_INDEX.md](CONCEPT_INDEX.md)**.

We're building on Anthropic's **Claude Agent SDK**, which is the same
technology behind Claude Code, packaged as a Python library so we can
write our own agents in code.

## What's in this repository

```
build-your-agent/               Fill in 6 blanks, get a real running agent -- no code required
  CLAUDE.md                       Your agent's role definition, with blanks
  BUILD_INSTRUCTIONS.md           What Claude does with your answers (for Claude, not you)
  README.md                       The exact prompt to paste, and what you'll get back
SCAFFOLDING.md                 The full glossary: six layers, loop, action tiers, hooks, oversight
CONCEPT_INDEX.md               Exactly which file demonstrates which concept, agent by agent
config/mcp_servers.py          Our 7 MCP connectors (the phone directory), in one place
config/action_tiers.py         Every tool on those 7 servers, graded read / draft / write / commit
agents/base.py                 Shared setup every agent uses (API key, tool wiring, guardrails, hooks)
agents/registry.py             A simple lookup table so any script can find any agent by name
agents/examples/                Single-agent examples
  account_briefing.py            Out of the loop -- reads CRM + support + Gary's notes, read-only
  social_listening.py            Out of the loop -- reads The Breeze, read-only
  ticket_triage.py               On the loop -- triages tickets, writes tags, uses task memory
  refund_recommendation.py       In the loop -- deliberately trips the commit-tier guardrail
agents/generated/                Agents built by walking through build-your-agent/ -- empty until you do
multi_agent/                   Multi-agent team examples
  incident_response.py           A lead agent delegating to two specialist sub-agents
observability/                 Trace, cost ledger, escalation queue, sampled-review queue
memory/                        Task memory (per-agent, reviewed) and organizational memory (shared)
evals/                         Eval framework + one case file per agent (evals/cases/)
templates/                     Skeletons to copy when you build your own
  agent_skeleton.py               Fill-in-the-blank single agent, organized by the six layers
  multi_agent_skeleton.py         Fill-in-the-blank multi-agent team, with the four tests built in
  AGENT_SPEC.template.md          The one-page spec worksheet: grade actions, name hooks, write escalation rungs
scripts/run_agent.py           Command-line tool to run any agent by name
scripts/run_evals.py           Run one or every agent's eval suite
scripts/show_costs.py          Print the token/dollar cost every run has incurred
.claude/commands/               Slash commands: /run-agent and /agent-costs, from inside Claude Code
requirements.txt                Python packages this project needs
.env.example                    Template for your local API key (never commit the real one)
```

## Our 7 MCP connectors

| Connector | Short name | What it's for |
|---|---|---|
| AirBook CRM | `crm` | Accounts, contacts, deals, Float Club members |
| AirWare ERP 4.7 | `erp` | SKUs, inventory, production batches, helium ledger |
| FloatDesk | `support` | Support tickets, macros, refunds |
| AirMail | `mail` | Inboxes, character email, the inter-agent bus |
| The Breeze | `social` | The social feed: trends, sentiment |
| Balloon Payments | `finance` | Ledger, margins, exposure, caps |
| The Gary Graph | `graph` | Knowledge graph + Gary's 43-year archive |

These are configured once in `config/mcp_servers.py`. None of them need a
username, password, or login of any kind. **If anything about a connector
ever asks for credentials, or a request fails with an authentication
error, stop and ask the instructor for help rather than guessing.**

## Action tiers: read, draft, write, commit

Every tool on those 7 connectors is graded in `config/action_tiers.py` by
how hard it is to undo:

| Tier | Meaning | Example from our servers |
|---|---|---|
| Read | Reversible. Let the agent run. | `search_accounts`, `get_ticket` |
| Draft | Reversible until sent. A human approves the send. | `draft_email` |
| Write | Needs an audit trail and a defined undo path. | `log_account_note`, `add_internal_note` |
| Commit | Human approval or a hard rule. Never inferred from a prompt. | `issue_refund`, `post_official`, `approve_and_send` |

It's not just a promise in a prompt: every agent gets a real code-level
guardrail (a "pre-tool-call hook," in the session's language) wired in by
`agents/base.py` that refuses any Commit-tier tool call outright,
regardless of what an agent's instructions say — see
`observability/hooks.py`. A sentence in a prompt is a suggestion. This is
a control. `agents/examples/refund_recommendation.py` is built specifically
so you can watch that denial happen against a live run.

For a Commit-tier action with a genuine dollar threshold ("refunds above
$X escalate, at or under it go through"), `build_agent_options()` takes a
`spend_limits` argument that wires a real number into that same hook,
plus `escalate_to` to name who a denial goes to in
`observability/escalations.jsonl` — see `agents/base.py`'s docstring, or
just use [`build-your-agent/`](build-your-agent/), which asks for both as
plain questions and wires them in for you.

## Quickstart

1. **Install Python 3.10 or newer**, if you don't already have it.
2. **Install the project's dependencies:**
   ```
   pip install -r requirements.txt
   ```
3. **Set up your API key.**
   - In the shared cloud environment for this course, this is already
     done for you (it's provided as `ANTHROPIC_API_KEY_AGNETIC_AI`).
   - Running on your own laptop: copy `.env.example` to a new file named
     `.env` and paste your key in.
4. **See what agents already exist:**
   ```
   python -m scripts.run_agent --list
   ```
5. **Run one:**
   ```
   python -m scripts.run_agent account-briefing "Float Club member Jane Doe"
   ```

   From inside Claude Code itself, the same thing is a slash command --
   see the next section.

You'll see the agent's reasoning stream by, a note every time it uses a
tool (calls one of our connectors), and a short summary of how many turns
it took and roughly what it cost. That cost is also permanently logged --
see [Observability: trace, cost, evals](#observability-trace-cost-evals)
below.

## Build your own agent (no coding required)

If you want your own agent for your own department and don't want to
touch any Python, use **[`build-your-agent/`](build-your-agent/)**
instead of the developer path below. Open this repo in Claude Code --
any working directory is fine, you don't need to navigate anywhere first
— and paste one prompt with six blanks filled in (your department, your
agent's goal, what it must never touch, your dollar hard limit, who
escalations go to, your success metric). Root `CLAUDE.md` recognizes
that request on sight and redirects to `build-your-agent/`'s files
automatically; Claude builds a real, registered, eval-covered agent from
your answers, then runs it live and shows you a tool-confirmed report
before you've written a line of code. See `build-your-agent/README.md`
for the exact prompt to copy.

## Running an agent from inside Claude Code

If you're working in this repo through Claude Code (the web app, the
desktop app, or the CLI), you don't need to type a raw terminal command.
Two slash commands are set up under `.claude/commands/`:

```
/run-agent account-briefing "Give me a briefing on the AutoPlex Collective account"
/agent-costs
```

`/run-agent` runs the agent and shows you its full output right in the
chat -- the same tool-use notes and cost line you'd see from the
terminal. Run it with no arguments and Claude will list the available
agents and ask which one you want. `/agent-costs` prints the running
token/dollar total from `observability/costs.jsonl` (optionally for just
one agent: `/agent-costs ticket-triage`).

## Adding a new single agent

For six blanks and no code, use [`build-your-agent/`](build-your-agent/)
instead (see above). This section is the manual, developer path — for
anything build-your-agent's six questions can't capture.

Copy **`templates/agent_skeleton.py`** — a blank version organized by the
six scaffolding layers (Model, Context, Tools, Control, Guardrails,
Observability), with a `TODO` for each one. Or copy one of the finished
examples in `agents/examples/` — pick whichever one's oversight level
(out of / on / in the loop; see below) is closest to your new agent's
job. Either way:

1. **Grade every tool you add** in `config/action_tiers.py` first, if it
   isn't graded yet — read, draft, write, or commit.
2. Write the system prompt: who this agent is, what it should do, and
   what it must never do.
3. List which connectors (`mcp_server_names`) and exact tools
   (`allowed_tools`) it needs — only what the job requires.
4. Add one import line to `agents/examples/__init__.py` so your new agent
   gets picked up automatically, and give it a unique name in its
   `@register("your-agent-name")` line *and* its `NAME`/`name=` argument
   — keep those identical.
5. **Add an eval suite** under `evals/cases/` (copy an existing file) and
   register it in `scripts/run_evals.py`'s `EVAL_MODULES`. Every agent in
   this repo ships with one — see
   [Observability: trace, cost, evals](#observability-trace-cost-evals).
6. Add a row to `CONCEPT_INDEX.md` describing its oversight level and
   whether it uses task or organizational memory.

Before giving an agent a Write or Commit-tier tool, fill out
**`templates/AGENT_SPEC.template.md`** — the one-page spec worksheet from
the workshop: name the hook, the numbered rule, the oversight level, and
the escalation path for that action, before anyone writes the code.

## Adding a new multi-agent team

Copy **`templates/multi_agent_skeleton.py`**, which has the four tests
for "do we actually need more than one agent?" built in as a checklist
— or `multi_agent/incident_response.py` for a finished example. The
pattern is:

- Define one `AgentDefinition` per specialist sub-agent, each with its
  own job description and its own narrow, graded list of tools.
- Write the lead agent's system prompt: what to hand off to which
  sub-agent, and how to combine their answers.
- List every connector any sub-agent needs in the lead agent's
  `mcp_server_names`.

Then add an import line to `multi_agent/__init__.py`, plus an eval file
under `evals/cases/`, same as a single agent above. See
[SCAFFOLDING.md](SCAFFOLDING.md#one-agent-or-many) for the four tests and
the three multi-agent patterns in full.

## Oversight: out of the loop, on the loop, in the loop

"Pick per action tier, not per agent — the same agent can be all three
across its own toolset." Our five example agents each lean on one
oversight level to keep the demonstration concrete:

| Oversight | What it means | Example agent |
|---|---|---|
| **Out of the loop** | The agent acts; nobody looks unless something breaks. Read-tier, reversible, high-volume. | `account-briefing`, `social-listening` |
| **On the loop** | The agent acts; a human reviews samples afterward. Write-tier, at volume. | `ticket-triage` — every write it makes is auto-queued in `observability/write_actions_for_review.jsonl` |
| **In the loop** | A human approves before anything consequential executes. | `refund-recommendation` — the commit-tier action is refused every time, and the agent hands the decision to a named human instead |

## Memory: working, task, organizational

| Tier | What it is | Where |
|---|---|---|
| **Working** | The conversation held for one run, thrown away when it ends. | Every agent gets this for free from the SDK — no code. |
| **Task** | Learned corrections across runs of one job. Needs a review path. | `memory/task_memory.py` + `memory/task/*.json` — the review path *is* git: a note only gets added by a human editing the file and having it reviewed like any other change. `ticket-triage` is the one agent that loads this. |
| **Organizational** | Shared policy across the whole enterprise. Read-only from an agent's side. | `memory/organizational.py` + `memory/organizational_notes.md` |

## Observability: trace, cost, evals

Every agent gets three things automatically, wired in by
`agents/base.py` — you don't write any code to get them:

- **Trace** — every tool call, its arguments, and its result, in order
  and timestamped, at `observability/traces/<agent>__<session_id>.jsonl`.
- **Cost** — one row per finished run, in tokens *and* dollars, appended
  to `observability/costs.jsonl`. Read the running total with
  `python -m scripts.show_costs` (or `/agent-costs` in Claude Code).
- **Escalations / sampled review** — a commit-tier denial or a failed
  tool call is automatically logged to `observability/escalations.jsonl`
  with a specific question for a human; every write-tier call is queued
  to `observability/write_actions_for_review.jsonl` for sampled review.

And every agent ships with an **eval suite** — a fixed set of prompts it
must handle correctly, checking which tools it did (and never) call:

```
python -m scripts.run_evals --list       # which agents have a suite
python -m scripts.run_evals account-briefing
python -m scripts.run_evals --all        # every agent -- costs real tokens
```

Each eval case is a real, billed call — its cost lands in
`observability/costs.jsonl` exactly like any other run, so eval spend is
never invisible.

## Safety notes (please read before giving an agent write access)

Four of our five example agents are deliberately cautious:
`account-briefing` and `social-listening` are read-only;
`ticket-triage`'s only write is a reversible, audit-trailed note; and
`incident-response`'s sub-agents can draft an email but are explicitly
told never to send or post it. `refund-recommendation` is the one
exception, and it's deliberate: it's built specifically to demonstrate
the commit-tier guardrail actually refusing a real tool call, live.

Every agent in this repo is also capped at a maximum number of turns
(`max_turns` in each agent's `build_agent_options()` call) so a confused
agent can't loop forever and rack up cost, and it has no access to
Claude's general-purpose computer tools (files, terminal commands, the
open web) — only to the specific business tools we hand it.

Before you let a *new* agent take a Commit-tier action for real (i.e.
with `allow_commit_tools`, not just to demonstrate a denial like
`refund-recommendation` does), fill out `templates/AGENT_SPEC.template.md`
with your team first: what's the worst case if it does this wrong, who
is the named human on the escalation path, and are you comfortable with
that in a simulation? Loosening these guardrails is a deliberate
decision, not a default.

## Troubleshooting

- **Error mentions `--dangerously-skip-permissions cannot be used with root/sudo`:**
  You're running inside a container as the `root` user (common on some
  cloud coding environments). Set `IS_SANDBOX=1` in your environment (or
  add it to your `.env` file) before running an agent, and it will work
  as normal.
- **Anything about credentials, tokens, or a login page:** none of our 7
  MCP connectors should ever ask for this. Stop and ask the instructor.

## Where to learn more

- **[SCAFFOLDING.md](SCAFFOLDING.md)** — the full glossary this repo is
  built from.
- **[CONCEPT_INDEX.md](CONCEPT_INDEX.md)** — exactly which file
  demonstrates which concept.
- [Claude Agent SDK documentation](https://code.claude.com/docs/en/agent-sdk) —
  the library this repository is built on.
- Ask the instructor if you ever hit an authentication error on one of
  our MCP connectors, or if you're not sure whether an action is safe to
  automate.
