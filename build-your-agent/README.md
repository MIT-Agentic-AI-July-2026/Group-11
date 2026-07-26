# Build your own agent

This folder is a self-service way to get a real, running agent out of
this repo without writing any code yourself. You answer six questions
in plain language; Claude does the rest -- fills in your agent's role
definition, builds it, registers it, gives it an eval, and then actually
runs it live against our systems so you can see it work.

## How to use this

1. Open this repository in Claude Code (or Claude Code on the web) with
   **this folder (`build-your-agent/`) as your working directory** --
   `cd build-your-agent` first if you're already in a session at the
   repo root. This matters: the prompt below refers to "CLAUDE.md in
   this folder," and that only resolves correctly if you're standing in
   this one, not the repo root.
2. Paste the prompt below, with the blanks filled in for your own team.
3. Read what comes back. Claude will read your six answers back to you
   first, in plain language, before building anything -- check it got
   them right.
4. At the end, Claude runs your new agent for real and shows you the
   output: its tools, one real record pulled from each connected system,
   and a one-paragraph status report where every fact is tool-confirmed
   (not guessed).

## The prompt

Copy this, fill in the blanks, and paste it in:

```
Read CLAUDE.md in this folder: it is my agent's role definition with
blanks. Fill the blanks from my answers here, rewrite the file, and
read the finished definition back to me. My department: ____. My
agent's goal in one sentence: ____. Its role boundary (what it never
touches): ____. Hard limit: refunds or spending above $____ escalate
instead of executing. Escalations go to ____ (a person, by name).
Success metric: ____. Then prove the agent is alive: list your tools,
pull one real record from each connected system, and give me a
one-paragraph state of my department, every fact tool-confirmed.
```

## What you get

- A finished, human-readable role definition in `CLAUDE.md` (this
  folder), matching what you told Claude, not a guess.
- A real agent file under `../agents/generated/<your-agent>.py`, built
  the same way every other agent in this repo is built -- see
  `../CONCEPT_INDEX.md` for what that means (six layers, action tiers,
  hooks, memory, oversight).
- Your dollar hard limit wired into an actual, deterministic check --
  not just a sentence in a prompt -- so a refund or spend request over
  your number is refused and logged for your named escalation contact,
  in code, every time.
- An eval case under `../evals/cases/`, so your agent's behavior can be
  re-checked later with `python -m scripts.run_evals <your-agent>`.
- A live run you can repeat any time with
  `python -m scripts.run_agent <your-agent> "<a new prompt>"` (from the
  repo root) or `/run-agent <your-agent> "<a new prompt>"` (from inside
  Claude Code), and a cost you can check with `/agent-costs`.

## If you want to build a second agent

Run the prompt again in a fresh Claude Code session, in this same
folder, with a new set of answers. `CLAUDE.md` here gets overwritten
each time to reflect whichever agent you built most recently -- the
agent files themselves accumulate in `../agents/generated/` and don't
go away. If you want to keep several finished role definitions on file
side by side, copy the filled-in `CLAUDE.md` somewhere else (e.g. next
to its agent file) before running the prompt again.

For anything more custom than six blanks can capture -- a multi-agent
team, a second commit-tier tool, task or organizational memory -- see
`../templates/agent_skeleton.py` / `../templates/multi_agent_skeleton.py`
and `../CLAUDE.md`'s "Adding a new agent" section instead.
