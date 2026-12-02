from invoice import line, total_line
from price import format_price


def test_format_price_with_currency():
    assert format_price(5, "€") == "€5.00"


def test_callers_pass_the_currency_through():
    assert line("pen", 5, "€") == "pen: €5.00"
    assert total_line([1, 2], "€") == "Total: €3.00"


def test_old_calls_still_work():
    assert format_price(5) == "$5.00"
    assert line("pen", 5) == "pen: $5.00"
    assert total_line([1, 2]) == "Total: $3.00"
