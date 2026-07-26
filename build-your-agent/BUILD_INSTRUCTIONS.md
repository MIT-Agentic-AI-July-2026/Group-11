# Build instructions (for Claude, not the human)

You are reading this because someone pasted the standard build prompt
with `CLAUDE.md` in this folder and their answers filled in after the
blanks. Do these steps, in order, in a single session. Don't ask
clarifying questions unless an answer is genuinely unusable (e.g. no
department at all) -- make a reasonable call and say what you assumed.

**Before step 3, go read the repo root's `CLAUDE.md` -- its "Adding a new
agent" section (six steps) is the actual build recipe every agent in
this repo follows, generated or not.** Nothing below repeats what that
section already says about how a new agent gets built into this repo;
it only tells you how to translate this one user's six plain-language
answers into the specific choices that recipe's steps ask for.

## 1. Fill the blanks and rewrite CLAUDE.md

Take the six answers from the user's message (department, goal, role
boundary, hard-limit dollar amount, escalation contact, success metric)
and rewrite `build-your-agent/CLAUDE.md` in place: same layout, blanks
replaced with their answers, verbatim -- don't paraphrase what they told
you. Replace the closing "Status: not built yet" line with the finished
line from step 6 once you get there (do this rewrite once, at the end,
not twice).

Then read the finished role definition back to the user in plain
language, in your reply -- not just "done," actually restate their six
answers back to them in a short paragraph so they can catch a mistake
before you build anything on top of it.

## 2. Pick a name and check it's free

Slug it from the department and goal, kebab-case, e.g. `support-cost-
watch`. Run `python -m scripts.run_agent --list` and make sure it's not
already taken; if it is, add a short suffix. (`@register(...)` also
raises if you get this wrong, so this isn't the only safety net -- just
the one that doesn't waste a build attempt.)

## 3. Translate department + goal into root CLAUDE.md's "mcp_server_names"

Read `config/mcp_servers.py`'s `SERVER_INFO` for what each of the 7
connectors actually is. Use the stated department and goal to pick the
smallest set that covers the job -- don't default to all 7, per root
CLAUDE.md's "request the narrowest ... the job actually needs." Rough
starting map (use judgment; the goal matters more than the department
label):

| Department sounds like... | Likely servers |
|---|---|
| Support / service / customer care | `support` (FloatDesk), `crm` (AirBook CRM) |
| Finance / accounting / billing | `finance` (Balloon Payments), `erp` (AirWare ERP) |
| Marketing / comms / social / PR | `social` (The Breeze), `mail` (AirMail) |
| Operations / production / fleet / supply chain | `erp` (AirWare ERP), `graph` (The Gary Graph) |
| Sales / accounts / partnerships | `crm` (AirBook CRM) |
| Executive / cross-functional / "everything" | whichever specific servers the *goal* actually touches -- still not all 7 by default |

## 4. Translate the goal + boundary into "allowed_tools", graded

Root CLAUDE.md's step 4 says grade every tool in `config/action_tiers.py`
before adding it. For this flow specifically: default to **read** (and
**draft**, if the goal is literally to prepare something for a human to
send) tools only. Add a **write** tool only if the stated goal requires
leaving a note or a log entry. Only reach for a **commit**-tier tool
(e.g. `issue_refund`, `set_refund_cap`, `post_official`, `reply_ticket`,
`approve_and_send`, `start_batch`, `expedite_cert`, `deactivate_promo`) if
the stated goal is specifically about that action -- and never put it in
`allow_commit_tools` (that bypasses the guardrail entirely; that is not
what the hard-limit blank asked for). The stated role boundary is what
you're excluding here -- if the boundary says "never touches refunds,"
no commit-tier support tool goes in `allowed_tools` at all, full stop.

## 5. Translate the hard limit + escalation contact into spend_limits / escalate_to

Root CLAUDE.md's step 4 already names this mechanism; here's how to fill
it in for this agent. If the goal involves a dollar amount at all
(refunds, spend, discounts, a financial control), pass:

```python
spend_limits={"mcp__support__issue_refund": ("amount_usd", 500.0)},
escalate_to="Priya Natarajan",
```

- The tuple is `(the tool's dollar-amount field name, the hard-limit
  number)`. Check the real tool's input schema before guessing the field
  name (e.g. `issue_refund` and `set_refund_cap` both use `amount_usd`).
- `escalate_to` is the named person from the user's answer -- it lands in
  every escalation this agent produces (not just this one tool), so use
  the same name for the whole agent, not per tool.

If the goal has no dollar amount in it at all, still record the answer
in the role definition (some teams want the number on file even if this
particular agent never reaches for money), but skip `spend_limits` --
there's nothing to wire it to.

## 6. Do root CLAUDE.md's steps 1, 2, 5, and 6 -- now that you know what to fill in

You now have everything those four steps ask for: which skeleton to
copy, the tool list and thresholds to put in it, and where to register
it. Specifically:

- Copy `templates/agent_skeleton.py` into `agents/generated/<slug>.py`
  (step 1). Fill in `NAME = "<slug>"`, a system prompt built from the six
  answers (who it is, what it must never touch, the hard limit and what
  happens above it, the success metric), and the `mcp_server_names`,
  `allowed_tools`, `spend_limits`/`escalate_to` from steps 3-5 above.
  Fill in the "Concepts this agent demonstrates" docstring block too
  (OVERSIGHT, MEMORY, GUARDRAILS), same as every other agent here.
- Register it and import it from `agents/generated/__init__.py` (step 2
  -- this is one of the three import locations that section now lists).
- Add an eval case under `evals/cases/<slug>.py` and register it in
  `scripts/run_evals.py`'s `EVAL_MODULES` (step 5). At minimum, one case
  checking the agent calls a real read tool from each connected server;
  if you wired `spend_limits`, a second case checking an over-the-limit
  request gets refused rather than executed.
- Add a row to `CONCEPT_INDEX.md`'s per-agent table (step 6): agent name,
  oversight level, memory beyond working (usually "none"), tools tier,
  and where the guardrail shows up (usually "Never triggered" for a
  read-only agent, or "Triggered above $X" if you wired `spend_limits`).

Now go back and finish the CLAUDE.md rewrite from step 1: replace the
"Status: not built yet" line with something like:

> *Status: built as `<slug>` -- see `agents/generated/<slug>.py`. Run it
> with `python -m scripts.run_agent <slug> "<prompt>"` or
> `/run-agent <slug> "<prompt>"` from inside Claude Code.*

## 7. Prove it's alive

Run it for real, right now, in this same session (see root CLAUDE.md's
"Running agents" section for the command shapes):

```
python -m scripts.run_agent <slug> "List your available tools, then pull one real record from each of your connected systems, then give a one-paragraph, tool-confirmed state of the <department> department."
```

(Or use the `/run-agent` slash command if you're inside Claude Code.)
Show the full output verbatim -- the tool calls it actually made, and
the final paragraph -- so the user sees this happen against the live
MCP servers, not a description of what it would do. If a tool call
fails or a hard limit fires, that's fine to show too; it's proof the
guardrail is real. End by pointing the user at `/agent-costs <slug>` (or
`python -m scripts.show_costs --agent <slug>`) to see what this run
cost.
