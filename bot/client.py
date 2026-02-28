import os
import logging
from binance.client import Client
from dotenv import load_dotenv

class BinanceFuturesClient:
    def __init__(self):
        load_dotenv()

        api_key = os.getenv("BINANCE_API_KEY")
        api_secret = os.getenv("BINANCE_API_SECRET")

        if not api_key or not api_secret:
            raise EnvironmentError("API credentials not found in .env file")

        self.client = Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=True
        )

        # Force Futures Testnet URL
        self.client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"

        logging.info("Initialized Binance Futures Testnet Client")

    def place_order(self, **kwargs):
        try:
            logging.info(f"Sending order request: {kwargs}")
            response = self.client.futures_create_order(**kwargs)
            logging.info(f"Received response: {response}")
            return response
        except Exception as e:
            logging.error(f"API error: {str(e)}")
            raise