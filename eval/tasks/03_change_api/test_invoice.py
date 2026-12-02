from invoice import line, total_line
from price import format_price


def test_format_price():
    assert format_price(5) == "$5.00"


def test_line():
    assert line("pen", 5) == "pen: $5.00"


def test_total_line():
    assert total_line([1, 2]) == "Total: $3.00"
