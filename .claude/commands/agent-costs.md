---
description: Show the token/dollar cost every agent run in this repo has incurred so far
argument-hint: [agent-name]
---

Run, from the repo root:

```
python -m scripts.show_costs
```

If `$ARGUMENTS` names a specific agent, run
`python -m scripts.show_costs --agent $ARGUMENTS` instead, to show every
logged run for just that one.

Show the user the full output verbatim — this reads
`observability/costs.jsonl`, the running ledger every agent run appends
to (see `agents/base.py` and `evals/framework.py`), so the numbers are
exactly what's on disk, not an estimate.

If it reports no runs logged yet, tell the user to run an agent first
with `/run-agent`.
