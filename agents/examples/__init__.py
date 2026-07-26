"""Importing this package registers every example single-agent.

Add a new agent by dropping a new module in this folder (copy
account_briefing.py, or templates/agent_skeleton.py for a blank version,
as a starting point) and importing it below.
"""

from . import account_briefing  # noqa: F401  (out of the loop)
from . import social_listening  # noqa: F401  (out of the loop)
from . import ticket_triage  # noqa: F401  (on the loop)
from . import refund_recommendation  # noqa: F401  (in the loop)
