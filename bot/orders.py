from bot.client import BinanceFuturesClient


class OrderService:
    def __init__(self):
        self.client = BinanceFuturesClient()

    def create_market_order(self, symbol, side, quantity):
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity
        )

    def create_limit_order(self, symbol, side, quantity, price):
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="LIMIT",
            quantity=quantity,
            price=price,
            timeInForce="GTC"
        )

    # BONUS 1: Stop-Limit Order (separate stop price and limit price)
    def create_stop_limit_order(self, symbol, side, quantity, price, stop_price):
        """
        Stop-Limit order:
        - stopPrice: triggers the order
        - price: the limit price at which to execute after trigger
        """
        return self.client.place_order(
            symbol=symbol,
            side=side,
            type="STOP",
            quantity=quantity,
            price=price,
            stopPrice=stop_price,
            timeInForce="GTC"
        )