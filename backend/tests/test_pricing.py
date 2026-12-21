import pytest

from app.llm import pricing
from app.llm.pricing import (
    PRICES_PER_MILLION_TOKENS,
    build_usage,
    calculate_cost,
    format_cost,
)


def test_cost_for_a_typical_request():
    cost = calculate_cost("gpt-4o-mini", 1200, 400)
    assert cost == pytest.approx(0.00042)


def test_cost_for_one_million_tokens_each_way():
    assert calculate_cost("gpt-4o-mini", 1_000_000, 1_000_000) == pytest.approx(0.75)


def test_zero_tokens_cost_nothing():
    assert calculate_cost("gpt-4o-mini", 0, 0) == 0


def test_dated_model_name_uses_the_base_price():
    dated = calculate_cost("gpt-4o-mini-2024-07-18", 1200, 400)
    assert dated == calculate_cost("gpt-4o-mini", 1200, 400)


def test_unknown_model_costs_nothing_instead_of_crashing():
    assert calculate_cost("some-brand-new-model", 1200, 400) == 0


def test_longest_matching_name_wins(monkeypatch):
    monkeypatch.setitem(PRICES_PER_MILLION_TOKENS, "gpt-4o", (5.0, 15.0))

    cost = calculate_cost("gpt-4o-mini-2024-07-18", 1_000_000, 0)

    assert cost == pytest.approx(0.15)


def test_build_usage_adds_up_the_tokens():
    usage = build_usage("gpt-4o-mini", 1200, 400)

    assert usage.prompt_tokens == 1200
    assert usage.completion_tokens == 400
    assert usage.total_tokens == 1600
    assert usage.cost_usd == pytest.approx(0.00042)


@pytest.mark.parametrize(
    ("cost", "expected"),
    [
        (0, "$0.00"),
        (0.000005, "<$0.0001"),
        (0.0001, "$0.0001"),
        (0.00042, "$0.0004"),
        (0.5, "$0.5000"),
    ],
)
def test_format_cost(cost, expected):
    assert format_cost(cost) == expected


def test_pricing_module_exposes_the_price_table():
    assert pricing.PRICES_PER_MILLION_TOKENS is PRICES_PER_MILLION_TOKENS
    assert "gpt-4o-mini" in PRICES_PER_MILLION_TOKENS


def test_gpt_oss_20b_uses_the_groq_list_price():
    assert PRICES_PER_MILLION_TOKENS["openai/gpt-oss-20b"] == (0.075, 0.30)

    cost = calculate_cost("openai/gpt-oss-20b", 1200, 400)

    assert cost == pytest.approx(0.00021)
    assert format_cost(cost) == "$0.0002"


def test_similar_model_names_do_not_borrow_each_others_price():
    assert calculate_cost("openai/gpt-oss-safeguard-20b", 1_000_000, 0) == 0


def test_every_listed_price_is_sensible():
    for model, (input_price, output_price) in PRICES_PER_MILLION_TOKENS.items():
        assert input_price >= 0, model
        assert output_price >= 0, model