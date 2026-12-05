import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))

import run_routing_eval  # noqa: E402

CASES = Path(__file__).resolve().parents[1] / "evals" / "routing_cases.jsonl"


def test_cases_file_is_well_formed():
    cases = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
    assert len(cases) >= 20
    for case in cases:
        assert set(case) == {"question", "trend", "sku", "compare"}
        if case["compare"]:
            assert case["trend"] and case["sku"]


def test_predicted_routes_reads_a_plan():
    plan = {"trend_query": "t", "sku_query": None, "compare": False, "execution_order": ["trend"]}
    assert run_routing_eval.predicted_routes(plan) == {"trend": True, "sku": False, "compare": False}
