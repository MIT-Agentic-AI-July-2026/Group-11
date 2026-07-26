---
description: Run one of this repo's agents on a prompt and show the output
argument-hint: <agent-name> "<prompt>"
---

Run one of this repository's agents and show the user exactly what it did.

If `$ARGUMENTS` is empty, or names an agent that doesn't exist: run
`python -m scripts.run_agent --list` from the repo root, show the user
the list, and ask which agent they want and what prompt to give it. Don't
guess an agent name.

Otherwise, run:

```
python -m scripts.run_agent $ARGUMENTS
```

from the repo root (the first word is the agent name, the rest is its
prompt — quote the prompt if it has spaces, e.g.
`/run-agent account-briefing "Give me a briefing on Jane Doe"`).

Then show the user the full output verbatim: every line the agent said,
every `[using tool: ...]` note, and the final `(turns: N, cost: $X)` line.
Don't summarize or trim it — the whole point of this command is to watch
the agent work, not to get a paraphrase.

If the run fails because of a missing API key or an `IS_SANDBOX` error,
explain the fix from README.md's Troubleshooting section rather than just
pasting the raw error.

Afterward, mention in one line that `/agent-costs` shows the running
token/dollar total across every run so far, if the user wants it.
