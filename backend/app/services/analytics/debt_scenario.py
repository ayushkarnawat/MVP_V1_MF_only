from decimal import Decimal


def rate_shock_move(modified_duration: Decimal, rate_change_pp: Decimal) -> Decimal:
    """Estimated percent move, ignoring convexity."""
    return -modified_duration * rate_change_pp


def credit_shock_move(modified_duration: Decimal, spread_pp: Decimal) -> Decimal:
    return -modified_duration * spread_pp


def fund_move(
    modified_duration: Decimal | None,
    rate_change_pp: Decimal,
    rating_mix: dict[str, Decimal],
    spread_pp: dict[str, Decimal],
) -> Decimal | None:
    """Combine rate and credit moves; rating weights are percentages (0 to 100)."""
    if modified_duration is None:
        return None
    credit_move = sum(
        (credit_shock_move(modified_duration, spread_pp.get(bucket, Decimal("0")))
         * weight / Decimal("100") for bucket, weight in rating_mix.items()),
        Decimal("0"),
    )
    return rate_shock_move(modified_duration, rate_change_pp) + credit_move
