import json

import main


def test_clean_floats_converts_numeric_strings():
    data = {"price": "19.99", "quantity": "42", "name": "Linen Shirt", "sku": "A-12"}
    assert main.clean_floats(data) == {
        "price": 19.99,
        "quantity": 42,
        "name": "Linen Shirt",
        "sku": "A-12",
    }


def test_clean_floats_leaves_unparseable_values():
    assert main.clean_floats({"version": "1.2.3"}) == {"version": "1.2.3"}


def test_clean_search_index_lowercases_and_strips_symbols():
    assert main.clean_search_index("  Coastal Grandmother!! 2025 ") == ["coastal grandmother 2025"]


def test_extract_trend_data_reads_a_full_grok_reply():
    trend = {
        "trend": "Quiet Luxury",
        "demographic": "Millennial professionals",
        "last_6_months": [40, 45, 50, 55, 60, 65],
        "next_12_months_forecast": [70] * 12,
        "products": [{"title": "Cashmere Crewneck"}, {"title": "Wide-Leg Trousers"}],
        "reviewSummary": {"positive": ["soft"], "negative": ["pricey"]},
        "trendDescription": "Understated, high-quality basics.",
    }
    reply = {"choices": [{"message": {"content": json.dumps(trend)}}]}

    result = main.extract_trend_data(reply)

    assert result["trend_name"] == "Quiet Luxury"
    assert result["last_6_months"] == [40, 45, 50, 55, 60, 65]
    assert len(result["next_12_months_forecast"]) == 12
    assert result["products"] == [{"title": "Cashmere Crewneck"}, {"title": "Wide-Leg Trousers"}]
    assert result["reviewSummary"] == {"positive": ["soft"], "negative": ["pricey"]}
    assert result["watchList"] is False


def test_extract_trend_data_falls_back_on_invalid_json():
    reply = {"choices": [{"message": {"content": "not json"}}]}

    result = main.extract_trend_data(reply)

    assert result["trend_name"] == "Unknown Trend"
    assert result["products"] == []
    assert result["averageMonthlyRevenue"] == {"value": 0.0, "sources": [], "volume": []}


def test_extract_trend_data_drops_badly_typed_fields():
    trend = {"trend": "Y2K", "last_6_months": "rising", "reviewSummary": {"positive": "great"}}
    reply = {"choices": [{"message": {"content": json.dumps(trend)}}]}

    result = main.extract_trend_data(reply)

    assert result["last_6_months"] == []
    assert result["reviewSummary"]["positive"] == []
