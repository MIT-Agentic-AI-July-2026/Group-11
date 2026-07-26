"""The MEMORY organ, minus working memory.

    Working memory        the conversation history `query()` holds for a
                           single run -- no code here, it's what the SDK
                           already gives every agent for free.
    Task memory            memory/task_memory.py + memory/task/*.json
    Organizational memory  memory/organizational.py + memory/organizational_notes.md

Not every agent needs task or organizational memory -- most of ours
don't. `agents/examples/ticket_triage.py` is the one example that loads
task memory, to keep the demonstration concrete instead of decorative.
"""
