import pytest

import main
import query_classifier


def test_plan_query_parses_fenced_json(fake_openai):
    fake = fake_openai(
        '```json\n{"trend_query": "linen trends", "sku_query": null, '
        '"compare": false, "execution_order": ["trend"]}\n```'
    )

    plan = main.plan_query("what is trending in linen?")

    assert plan == {
        "trend_query": "linen trends",
        "sku_query": None,
        "compare": False,
        "execution_order": ["trend"],
    }
    assert fake.requests[0]["messages"][1]["content"] == "what is trending in linen?"
    assert fake.requests[0]["temperature"] == 0


def test_plan_query_raises_on_unparseable_reply(fake_openai):
    fake_openai("I think you should look at trends.")

    with pytest.raises(ValueError, match="Failed to parse JSON"):
        main.plan_query("anything")


@pytest.fixture
def agents(monkeypatch):
    """Replace the trend, SKU and synthesis steps with recorders."""
    calls = []
    monkeypatch.setattr(main, "trend_agent", lambda q: calls.append(("trend", q)) or "TREND")
    monkeypatch.setattr(main, "sku_agent", lambda q: calls.append(("sku", q)) or "SKU")
    monkeypatch.setattr(main, "insight_synthesizer", lambda t, s: f"synth(trend={t}, sku={s})")
    return calls


def _plan(monkeypatch, **plan):
    monkeypatch.setattr(main, "plan_query", lambda _: plan)


def test_trend_only_question_calls_only_trend_agent(monkeypatch, agents):
    _plan(monkeypatch, trend_query="linen", sku_query=None, compare=False, execution_order=["trend"])

    assert main.orchestrate_with_llm("q") == "synth(trend=TREND, sku=None)"
    assert agents == [("trend", "linen")]


def test_sku_only_question_calls_only_sku_agent(monkeypatch, agents):
    _plan(monkeypatch, trend_query=None, sku_query="low stock", compare=False, execution_order=["sku"])

    assert main.orchestrate_with_llm("q") == "synth(trend=None, sku=SKU)"
    assert agents == [("sku", "low stock")]


def test_compare_trend_first_feeds_trends_into_sku_search(monkeypatch, agents):
    _plan(monkeypatch, trend_query="fall trends", sku_query="my jackets", compare=True,
          execution_order=["trend", "sku"])

    assert main.orchestrate_with_llm("q") == "synth(trend=TREND, sku=SKU)"
    assert agents == [
        ("trend", "fall trends"),
        ("sku", "Which products align with the following trends: TREND"),
    ]


def test_compare_sku_first_runs_both_agents_in_order(monkeypatch, agents):
    _plan(monkeypatch, trend_query="fall trends", sku_query="my jackets", compare=True,
          execution_order=["sku", "trend"])

    main.orchestrate_with_llm("q")

    assert agents == [("sku", "my jackets"), ("trend", "fall trends")]


def test_empty_plan_returns_fallback_message(monkeypatch, agents):
    _plan(monkeypatch, trend_query=None, sku_query=None, compare=False, execution_order=[])

    assert main.orchestrate_with_llm("hello") == "Unable to determine a valid task from input."
    assert agents == []


@pytest.mark.parametrize(
    "classification, expected",
    [
        ({"product_related": True, "trend_related": False}, {"product_subquery": "q", "trend_subquery": None}),
        ({"product_related": False, "trend_related": True}, {"product_subquery": None, "trend_subquery": "q"}),
        ({"product_related": False, "trend_related": False}, {"product_subquery": None, "trend_subquery": None}),
    ],
)
def test_decompose_query_single_intent_needs_no_model_call(classification, expected):
    assert query_classifier.decompose_query("q", classification) == expected


def test_trend_extraction_never_evaluates_code(fake_openai):
    fake_openai("__import__('os').system('echo pwned')")

    assert main.extract_trends_from_chat_history([{"user": "hi", "bot": "hello"}]) == []


def test_trend_extraction_accepts_python_list_literal(fake_openai):
    fake_openai("['Quiet Luxury', 'Gorpcore']")

    assert main.extract_trends_from_chat_history([{"user": "hi"}]) == ["Quiet Luxury", "Gorpcore"]
