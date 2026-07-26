"""Print the token/dollar cost every agent run in this repo has incurred.

Usage:
    python -m scripts.show_costs                 # summary, all agents
    python -m scripts.show_costs --agent NAME     # every row for one agent
    python -m scripts.show_costs --raw            # every row, all agents

Reads observability/costs.jsonl -- one row per finished run, written by
agents.base.run_and_print() and by every eval case (evals/framework.py).
Nothing here re-queries the API; it's a plain read of the ledger.
"""

from __future__ import annotations

import argparse

from observability.costs import read_all, summarize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", help="Show every logged run for one agent only")
    parser.add_argument("--raw", action="store_true", help="Print every row, not just a summary")
    args = parser.parse_args()

    rows = read_all()
    if args.agent:
        rows = [r for r in rows if r["agent"] == args.agent]

    if args.raw or args.agent:
        if not rows:
            print("No runs logged yet. Run an agent first (python -m scripts.run_agent ...).")
            return
        for row in rows:
            cost = f"${row['total_cost_usd']:.4f}" if row.get("total_cost_usd") else "n/a"
            print(
                f"{row['ts']}  {row['agent']:<24} turns={row['num_turns']:<3} "
                f"in={row.get('input_tokens')} out={row.get('output_tokens')} "
                f"cache_read={row.get('cache_read_input_tokens')} cost={cost}"
            )
        return

    summary = summarize()
    if summary["total_runs"] == 0:
        print("No runs logged yet. Run an agent first (python -m scripts.run_agent ...).")
        return

    print(f"Total runs logged: {summary['total_runs']}")
    print(f"Total cost: ${summary['total_cost_usd']:.4f}\n")
    print(f"{'agent':<24} {'runs':>6} {'output tokens':>15} {'cost':>10}")
    for agent, totals in sorted(summary["by_agent"].items()):
        print(
            f"{agent:<24} {totals['runs']:>6} {totals['output_tokens']:>15} "
            f"${totals['cost_usd']:>9.4f}"
        )


if __name__ == "__main__":
    main()
