from app.schemas.summary import UsageInfo


PRICES_PER_MILLION_TOKENS: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "openai/gpt-oss-20b": (0.075, 0.30),
}


def _find_prices(model: str) -> tuple[float, float]:
    """Look up the prices for a model. Unknown models are treated as free."""
    if model in PRICES_PER_MILLION_TOKENS:
        return PRICES_PER_MILLION_TOKENS[model]

    for name in sorted(PRICES_PER_MILLION_TOKENS, key=len, reverse=True):
        if model.startswith(name):
            return PRICES_PER_MILLION_TOKENS[name]

    return (0.0, 0.0)


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Return the estimated cost of one request in US dollars."""
    input_price, output_price = _find_prices(model)

    cost = (prompt_tokens / 1_000_000) * input_price + (
        completion_tokens / 1_000_000
    ) * output_price

    return round(cost, 6)


def build_usage(model: str, prompt_tokens: int, completion_tokens: int) -> UsageInfo:
    """Package token counts and cost into the UsageInfo shape from Step 2."""
    return UsageInfo(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
        cost_usd=calculate_cost(model, prompt_tokens, completion_tokens),
    )


def format_cost(cost_usd: float) -> str:
    """Turn 0.00042 into a friendly string like '$0.0004'."""
    if cost_usd == 0:
        return "$0.00"
    if cost_usd < 0.0001:
        return "<$0.0001"
    return f"${cost_usd:.4f}"