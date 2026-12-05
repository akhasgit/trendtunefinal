"""Score the planner's routing decisions against a labelled question set.

The planner (main.plan_query) decides whether a question needs the trend agent,
the SKU agent, or both. This script runs it on every case in routing_cases.jsonl
and reports accuracy for each decision.

Usage, from backend/ with OPENAI_API_KEY set:
    python evals/run_routing_eval.py
    python evals/run_routing_eval.py --cases evals/routing_cases.jsonl --show-failures
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import plan_query  # noqa: E402


def predicted_routes(plan: dict) -> dict:
    order = plan.get("execution_order") or []
    return {
        "trend": bool(plan.get("trend_query")) and "trend" in order,
        "sku": bool(plan.get("sku_query")) and "sku" in order,
        "compare": bool(plan.get("compare")),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=Path(__file__).with_name("routing_cases.jsonl"))
    parser.add_argument("--show-failures", action="store_true")
    args = parser.parse_args()

    cases = [json.loads(line) for line in Path(args.cases).read_text().splitlines() if line.strip()]
    fields = ("trend", "sku", "compare")
    correct = {f: 0 for f in fields}
    exact = 0
    failures = []

    for case in cases:
        try:
            got = predicted_routes(plan_query(case["question"]))
        except ValueError as err:
            got = {f: None for f in fields}
            failures.append((case["question"], f"unparseable plan: {err}"))
        for f in fields:
            correct[f] += got[f] == case[f]
        if all(got[f] == case[f] for f in fields):
            exact += 1
        else:
            expected = {f: case[f] for f in fields}
            failures.append((case["question"], f"expected {expected}, got {got}"))

    n = len(cases)
    print(f"Routing eval on {n} cases\n")
    print("| Decision | Accuracy |")
    print("| --- | --- |")
    for f in fields:
        print(f"| {f} | {correct[f]}/{n} ({correct[f] / n:.0%}) |")
    print(f"| all three correct | {exact}/{n} ({exact / n:.0%}) |")

    if args.show_failures and failures:
        print("\nFailures:")
        for question, reason in failures:
            print(f"- {question}\n  {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
