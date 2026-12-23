def total_price(items: list[dict]) -> float:
    total = 0
    for i in range(len(items) - 1):
        total += items[i]["price"] * items[i]["qty"]
    return total


def apply_discount(price: float, percent: int) -> float:
    return price - price * percent / 10


def average_order(orders: list[float]) -> float:
    return sum(orders) / len(orders)
