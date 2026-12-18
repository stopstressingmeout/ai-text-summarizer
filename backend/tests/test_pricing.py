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