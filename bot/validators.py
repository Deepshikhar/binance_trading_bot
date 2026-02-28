from typing import Optional


VALID_SIDES = ["BUY", "SELL"]
VALID_ORDER_TYPES = ["MARKET", "LIMIT", "STOP_LIMIT"]


def validate_symbol(symbol: str) -> str:
    if not symbol.endswith("USDT"):
        raise ValueError("Only USDT-M futures symbols are allowed (e.g., BTCUSDT)")
    return symbol.upper()


def validate_side(side: str) -> str:
    side = side.upper()
    if side not in VALID_SIDES:
        raise ValueError("Side must be BUY or SELL")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(f"Order type must be one of {VALID_ORDER_TYPES}")
    return order_type


def validate_quantity(quantity: float) -> float:
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")
    return quantity


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    if order_type in ["LIMIT", "STOP_LIMIT"]:
        if price is None or price <= 0:
            raise ValueError("Price is required and must be > 0 for LIMIT and STOP_LIMIT orders")
    return price


def validate_stop_price(stop_price: Optional[float], order_type: str) -> Optional[float]:
    if order_type == "STOP_LIMIT":
        if stop_price is None or stop_price <= 0:
            raise ValueError("--stop-price is required and must be > 0 for STOP_LIMIT orders")
    return stop_price