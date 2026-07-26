"""Command-line entry point for running any agent registered in this repo.

Usage:
    python -m scripts.run_agent --list
    python -m scripts.run_agent account-briefing "Float Club member Jane Doe"
    python -m scripts.run_agent incident-response "Customers on The Breeze are complaining about slow deliveries out of the Ohio plant"

Every run's cost is logged to observability/costs.jsonl -- see
`python -m scripts.show_costs` for a running total. See
`python -m scripts.run_evals --all` to run every agent's eval suite
instead of a one-off prompt.
"""

from __future__ import annotations

import argparse
import asyncio

import agents.examples  # noqa: F401  (importing registers every example agent)
import agents.generated  # noqa: F401  (registers agents built via build-your-agent/)
import multi_agent  # noqa: F401  (importing registers every example team)
from agents.base import run_and_print
from agents.registry import AGENTS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "agent", nargs="?", help="Name of a registered agent (see --list)"
    )
    parser.add_argument("prompt", nargs="?", help="What to ask the agent to do")
    parser.add_argument(
        "--list", action="store_true", help="List available agents and exit"
    )
    args = parser.parse_args()

    if args.list or not args.agent:
        print("Available agents:")
        for name in sorted(AGENTS):
            print(f"  - {name}")
        return

    if args.agent not in AGENTS:
        parser.error(
            f"Unknown agent {args.agent!r}. Run with --list to see available agents."
        )

    if not args.prompt:
        parser.error("a prompt is required unless you pass --list")

    options = AGENTS[args.agent]()
    asyncio.run(run_and_print(args.agent, options, args.prompt))


if __name__ == "__main__":
    main()
