from price import format_price


def line(name, amount):
    return f"{name}: {format_price(amount)}"


def total_line(amounts):
    return f"Total: {format_price(sum(amounts))}"
