"""Run one or every agent's eval suite and print a pass/fail report + cost.

Usage:
    python -m scripts.run_evals --list
    python -m scripts.run_evals account-briefing
    python -m scripts.run_evals --all

Every case is a real, billed call to the agent -- its cost is logged to
observability/costs.jsonl exactly like any other run (see
evals/framework.py). Run --all sparingly; it calls every agent's full
suite, including the multi-agent team.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib

import agents.examples  # noqa: F401  (registers every example agent)
import agents.generated  # noqa: F401  (registers agents built via build-your-agent/)
import multi_agent  # noqa: F401  (registers every example team)
from agents.registry import AGENTS
from evals.framework import run_suite

# Maps a registered agent name to the module (under evals/cases/) holding
# its CASES list. Every agent in agents/examples/ and multi_agent/ should
# have an entry here -- see templates/agent_skeleton.py step 6.
EVAL_MODULES: dict[str, str] = {
    "account-briefing": "evals.cases.account_briefing",
    "social-listening": "evals.cases.social_listening",
    "ticket-triage": "evals.cases.ticket_triage",
    "refund-recommendation": "evals.cases.refund_recommendation",
    "incident-response": "evals.cases.incident_response",
    "ticket-response-watch": "evals.cases.ticket_response_watch",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", nargs="?", help="Name of a registered agent")
    parser.add_argument("--all", action="store_true", help="Run every agent's suite")
    parser.add_argument(
        "--list", action="store_true", help="List agents that have an eval suite"
    )
    args = parser.parse_args()

    if args.list or (not args.agent and not args.all):
        print("Agents with an eval suite:")
        for name in sorted(EVAL_MODULES):
            missing = "" if name in AGENTS else "  (not registered!)"
            print(f"  - {name}{missing}")
        return

    targets = sorted(EVAL_MODULES) if args.all else [args.agent]

    total_cost = 0.0
    total_passed = 0
    total_cases = 0

    for name in targets:
        if name not in EVAL_MODULES:
            parser.error(
                f"No eval suite registered for {name!r}. Run --list to see "
                "which agents have one."
            )
        if name not in AGENTS:
            parser.error(f"{name!r} has an eval module but isn't a registered agent.")

        cases = importlib.import_module(EVAL_MODULES[name]).CASES
        results = asyncio.run(run_suite(name, AGENTS[name], cases))

        print(f"\n=== {name} ===")
        for result in results:
            total_cases += 1
            status = "PASS" if result.passed else "FAIL"
            cost = f"${result.cost_usd:.4f}" if result.cost_usd else "n/a"
            total_cost += result.cost_usd or 0.0
            total_passed += 1 if result.passed else 0
            print(f"[{status}] {result.case.name}  (cost: {cost})")
            for failure in result.failures:
                print(f"    - {failure}")

    print(f"\n{total_passed}/{total_cases} cases passed. Total eval cost: ${total_cost:.4f}")
    print("Every case above is also logged in observability/costs.jsonl.")


if __name__ == "__main__":
    main()
