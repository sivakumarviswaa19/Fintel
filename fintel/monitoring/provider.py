import os
from dotenv import load_dotenv
load_dotenv()

import httpx
api_key=os.getenv("TWELVE_DATA_API_KEY")
BASE_URL = "https://api.twelvedata.com"

def normalize_ticker(ticker):
    if ticker.endswith(".NS"):
        return ticker.removesuffix(".NS"), "NSE"

    if ticker.endswith(".BO"):
        return ticker.removesuffix(".BO"), "BSE"

    return ticker, None

async def get_twelve_data_price(ticker):
    symbol,exchange=normalize_ticker(ticker)

    params={
        "symbol": symbol,
        "apikey": api_key,
    }
    if exchange:
        params["exchange"] = exchange

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(f"{BASE_URL}/price",params=params)

        response.raise_for_status()

        data = response.json()
    if data.get("status")=="error":
        raise ValueError(f"Twelve data price retrieval error")
    price=float(data.get("price"))
    return {
        "current_price":price,
        "ticker":ticker
    }





