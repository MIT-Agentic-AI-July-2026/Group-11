# My agent's role definition

**Claude: before you do anything else with this file, read
`BUILD_INSTRUCTIONS.md` in this same folder.** It tells you exactly what
to do with the answers below -- fill the blanks, rewrite this file, read
it back, then build and run a real agent from it. Don't skip it and
improvise; the whole point of this folder is that the steps are written
down once, the same way for everyone.

---

**My department:** customer ops

**My agent's goal, in one sentence:** decrease response time to tickets

**Its role boundary (what it never touches):** never touches any refunds
or payments in the finance system

**Hard limit:** refunds or spending above $0 escalate instead of
executing.

**Escalations go to:** Paul Cheek (a person, by name)

**Success metric:** new ticket response time

---

*Status: built as `ticket-response-watch` -- see
`agents/generated/ticket_response_watch.py`. Run it with
`python -m scripts.run_agent ticket-response-watch "<prompt>"` or
`/run-agent ticket-response-watch "<prompt>"` from inside Claude Code.*
