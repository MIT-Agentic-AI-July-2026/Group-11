# Group 15 — Parade Week Agents

This repository is where our group builds AI "agents" that can log into
our simulated business systems, look things up, and take action on our
behalf during the Parade Week simulation.

If you've never built anything like this before, that's exactly who this
README is written for. No prior AI or coding background assumed.

## The big idea, in plain English

Think of a normal AI chat as a very smart intern who can only talk — you
ask a question, they answer from what they already know, and that's it.

An **agent** is that same smart intern, but now with a phone on their
desk and a list of phone numbers for every department in the company:
the CRM, the finance system, the support desk, and so on. When you give
the agent a task, it can pick up the phone, call the right department,
get real answers, and use those answers to do the job — not just guess.

- **MCP server** = one of those phone lines. "MCP" is just the technical
  name for the connection method; you can read it as "connector." We
  have seven of them (see the table below), one per business system.
- **Tool** = one specific thing an agent can do over a given phone line,
  like "look up an account" or "issue a refund." Every tool an agent has
  is a capability someone deliberately chose to give it.
- **Agent** = an AI given a job description (a system prompt) and a
  specific set of tools it's allowed to use to do that job.
- **Multi-agent system** = one "coordinator" agent that acts like a
  manager, splitting a bigger job into pieces and handing each piece to a
  specialist helper agent (a "subagent"), then combining their answers
  into one result.

We're building on Anthropic's **Claude Agent SDK**, which is the same
technology behind Claude Code, packaged as a Python library so we can
write our own agents in code.

## What's in this repository

```
config/mcp_servers.py       Our 7 MCP connectors (the phone directory), in one place
agents/base.py               Shared setup every agent uses (API key, tool wiring, safety defaults)
agents/registry.py           A simple lookup table so any script can find any agent by name
agents/examples/              Single-agent examples -- start here
  account_briefing.py           Reads CRM + support + Gary's notes, writes a short briefing
multi_agent/                  Multi-agent team examples
  incident_response.py          A coordinator delegating to two specialist subagents
scripts/run_agent.py          Command-line tool to run any agent by name
requirements.txt              Python packages this project needs
.env.example                  Template for your local API key (never commit the real one)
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

You'll see the agent's reasoning stream by, a note every time it uses a
tool (calls one of our connectors), and a short summary of how many turns
it took and roughly what it cost.

## Adding a new single agent

Copy `agents/examples/account_briefing.py` to a new file in that same
folder and change three things:

1. **The system prompt** — a plain-English job description: who this
   agent is, what it should do, and what it should never do.
2. **`mcp_server_names`** — which connectors (from the table above) it
   needs, by short name.
3. **`allowed_tools`** — the exact tools it's allowed to use. Only list
   what the job actually requires — this is the safety guardrail. Think
   of it as handing the agent specific keys off a keyring, not the whole
   ring.

Then add one import line to `agents/examples/__init__.py` so your new
agent gets picked up automatically, and give it a unique name in its
`@register("your-agent-name")` line.

## Adding a new multi-agent team

Copy `multi_agent/incident_response.py` as your starting point. The
pattern is:

- Define one `AgentDefinition` per specialist "subagent," each with its
  own job description and its own narrow list of tools.
- Write a coordinator system prompt that explains what to hand off to
  which specialist, and how to combine their answers.
- List every connector any subagent needs in the coordinator's
  `mcp_server_names`.

Then add an import line to `multi_agent/__init__.py`, same as above.

## Safety notes (please read before giving an agent write access)

Our two example agents are deliberately cautious:

- `account-briefing` is **read-only** — it can only look things up.
- `incident-response`'s subagents can draft an email, but are explicitly
  told never to send it or post anything publicly.

Every agent in this repo is also capped at a maximum number of turns
(`max_turns` in `agents/base.py`) so a confused agent can't loop forever
and rack up cost, and it has no access to Claude's general-purpose
computer tools (files, terminal commands, the open web) — only to the
specific business tools we hand it.

Before you let an agent take a real action (send an email, issue a
refund, post publicly), think it through with your team first: what's
the worst case if it does this wrong, and are we comfortable with that
in a simulation? Loosening these guardrails is a deliberate decision,
not a default.

## Troubleshooting

- **Error mentions `--dangerously-skip-permissions cannot be used with root/sudo`:**
  You're running inside a container as the `root` user (common on some
  cloud coding environments). Set `IS_SANDBOX=1` in your environment (or
  add it to your `.env` file) before running an agent, and it will work
  as normal.
- **Anything about credentials, tokens, or a login page:** none of our 7
  MCP connectors should ever ask for this. Stop and ask the instructor.

## Where to learn more

- [Claude Agent SDK documentation](https://code.claude.com/docs/en/agent-sdk) —
  the library this repository is built on.
- Ask the instructor if you ever hit an authentication error on one of
  our MCP connectors, or if you're not sure whether an action is safe to
  automate.
