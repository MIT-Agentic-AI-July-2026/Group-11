"""Registry of the Parade Week MCP servers for this group.

An "MCP server" is like a phone line into one of our simulated business
systems (the CRM, the ERP, support desk, and so on). When an agent "calls"
one of these tools, it's really sending a request down that phone line and
getting an answer back.

TEMPLATE NOTE: the URLs below are placeholders. Before running any agent,
replace YOUR_GROUP_ID with the group ID your instructor assigned you (and
the host below if you were given a different one). None of them need a
username, password, token, or OAuth login — if one of them ever asks you
for credentials, stop and ask the instructor for help before going further.

Every agent in this repo should get its MCP server list from
``get_mcp_servers()`` below rather than hardcoding a URL, so that if a URL
ever needs to change we only have to change it in one place.
"""

from __future__ import annotations

from claude_agent_sdk.types import McpHttpServerConfig

# Short name -> (human-readable label, one-line description). Used for
# help text and README generation; has no effect on how the agent connects.
SERVER_INFO: dict[str, tuple[str, str]] = {
    "crm": ("AirBook CRM", "Accounts, contacts, deals, Float Club members"),
    "erp": ("AirWare ERP 4.7", "SKUs, inventory, production batches, helium ledger"),
    "support": ("FloatDesk", "Support tickets, macros, refunds"),
    "mail": ("AirMail", "Inboxes, character email, the inter-agent bus"),
    "social": ("The Breeze", "The social feed: trends, sentiment"),
    "finance": ("Balloon Payments", "Ledger, margins, exposure, caps"),
    "graph": ("The Gary Graph", "Knowledge graph + Gary's 43-year archive"),
}

# Short name -> connection config. Kept as literal, verbatim URLs (including
# the /YOUR_GROUP_ID path) rather than built up from pieces, so there is no
# risk of a typo sneaking in through string formatting.
#
# TEMPLATE NOTE: replace YOUR_GROUP_ID (and the host, if different) with
# the values your instructor gave you before running any agent.
MCP_SERVERS: dict[str, McpHttpServerConfig] = {
    "crm": {"type": "http", "url": "https://parade.paulcheek.com/mcp/crm/YOUR_GROUP_ID"},
    "erp": {"type": "http", "url": "https://parade.paulcheek.com/mcp/erp/YOUR_GROUP_ID"},
    "support": {"type": "http", "url": "https://parade.paulcheek.com/mcp/support/YOUR_GROUP_ID"},
    "mail": {"type": "http", "url": "https://parade.paulcheek.com/mcp/comms/YOUR_GROUP_ID"},
    "social": {"type": "http", "url": "https://parade.paulcheek.com/mcp/social/YOUR_GROUP_ID"},
    "finance": {"type": "http", "url": "https://parade.paulcheek.com/mcp/finance/YOUR_GROUP_ID"},
    "graph": {"type": "http", "url": "https://parade.paulcheek.com/mcp/gary/YOUR_GROUP_ID"},
}


def get_mcp_servers(*names: str) -> dict[str, McpHttpServerConfig]:
    """Look up MCP server configs by short name.

    Call with no arguments to get every server this group has. Call with
    specific names (e.g. ``get_mcp_servers("crm", "support")``) to hand an
    agent only the connectors it actually needs.

    Raises ``KeyError`` on an unknown name rather than silently ignoring it,
    so a typo shows up immediately instead of quietly giving an agent zero
    tools.
    """
    if not names:
        return dict(MCP_SERVERS)

    unknown = set(names) - MCP_SERVERS.keys()
    if unknown:
        raise KeyError(
            f"Unknown MCP server name(s): {sorted(unknown)}. "
            f"Available names: {sorted(MCP_SERVERS)}"
        )
    return {name: MCP_SERVERS[name] for name in names}
