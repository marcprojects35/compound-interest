from decimal import Decimal

import pytest

from compound_interest import format_brl, monthly_rate, parse_decimal, simulate


def test_annual_rate_converts_to_effective_monthly():
    # 12% ao ano não são 1% ao mês: 1% ao mês rende 12,68% ao ano.
    rate = monthly_rate(Decimal("12"))
    assert Decimal("0.0094") < rate < Decimal("0.0095")
    assert abs((1 + rate) ** 12 - Decimal("1.12")) < Decimal("0.0000001")


def test_principal_only_matches_closed_form():
    result = simulate(Decimal("10000"), Decimal("0"), Decimal("10"), 120)
    expected = Decimal("10000") * Decimal("1.10") ** 10
    assert abs(result.final_balance - expected) < Decimal("0.01")
    assert result.total_contributed == Decimal("10000.00")


def test_monthly_contributions_add_up():
    result = simulate(Decimal("0"), Decimal("500"), Decimal("10"), 120)
    assert result.total_contributed == Decimal("60000.00")
    assert result.final_balance > result.total_contributed
    assert result.total_interest == result.final_balance - result.total_contributed
    assert len(result.rows) == 120


def test_contribution_at_start_earns_one_extra_month():
    end = simulate(Decimal("0"), Decimal("1000"), Decimal("12"), 12)
    start = simulate(
        Decimal("0"), Decimal("1000"), Decimal("12"), 12,
        contribution_at_start=True,
    )
    assert start.final_balance > end.final_balance


def test_zero_rate_is_just_the_sum():
    result = simulate(Decimal("1000"), Decimal("100"), Decimal("0"), 10)
    assert result.final_balance == Decimal("2000.00")
    assert result.total_interest == Decimal("0.00")


def test_rejects_empty_simulation():
    with pytest.raises(ValueError):
        simulate(Decimal("0"), Decimal("0"), Decimal("10"), 12)


def test_parse_and_format_brazilian_values():
    assert parse_decimal("10.000,50") == Decimal("10000.50")
    assert parse_decimal("500") == Decimal("500")
    assert format_brl(Decimal("1234567.89")) == "R$ 1.234.567,89"
