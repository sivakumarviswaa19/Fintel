from fastmcp import Client
from pathlib import Path
import asyncio
import os
import json
import httpx

SERVER_PATH = (
    Path(__file__).parent
    / "yahoo-finance-mcp"
    / "server.py"
)

ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")
ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"

client=Client(SERVER_PATH)

def normalize_alpha_symbol(ticker: str):

    ticker = ticker.upper()

    if ticker.endswith(".NS"):
        raise ValueError(f"Alpha Vantage NSE support not verified for {ticker}")

    if ticker.endswith(".BO"):
        return ticker.removesuffix(".BO") + ".BSE"

    return ticker

async def get_tools():
    async with client:
        result=await client.list_tools()
        tool=[]
        for i in result:
            tool.append(i.name)
        return tool

async def alpha_vantage_get_price_history(ticker: str):

    symbol = normalize_alpha_symbol(ticker)

    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": symbol,
        "outputsize": "compact",
        "apikey": ALPHA_VANTAGE_API_KEY
    }

    async with httpx.AsyncClient(timeout=30) as http:
        response = await http.get(ALPHA_VANTAGE_URL,params=params)

        response.raise_for_status()
        data = response.json()


    if "Error Message" in data:
        raise ValueError(data["Error Message"])

    if "Note" in data or "Information" in data:
        raise ValueError(data.get("Note") or data.get("Information"))

    time_series = data.get("Time Series (Daily)")

    if not time_series:
        raise ValueError(f"No historical data available for {ticker}: {data}")

    history = []

    for date, values in sorted(time_series.items(),reverse=True):

        history.append({
            "Date": date,
            "Open": float(values["1. open"]),
            "High": float(values["2. high"]),
            "Low": float(values["3. low"]),
            "Close": float(values["4. close"]),
            "Volume": int(values["5. volume"])
        })

    return history

async def get_price_history(ticker):

    try:
        async with client:

            response = await client.call_tool(
                "get_historical_stock_prices",
                {"ticker": ticker}
            )

        data = json.loads(response.content[0].text)

        if not isinstance(data, list) or not data:
            raise ValueError("Yahoo returned empty history")

        return data

    except Exception as e:
        print(f"Yahoo Finance failed: {e}")

    try:
        data = await alpha_vantage_get_price_history(ticker)

        if not isinstance(data, list) or not data:
            raise ValueError("Alpha Vantage returned empty history")

        print(f"Using Alpha Vantage history for {ticker}")
        return data

    except Exception as e:
        print(f"Alpha Vantage failed: {e}")

    raise ValueError(f"All historical data providers failed for {ticker}")

def is_valid_stock_info(data: dict, ticker: str) -> bool:

    if not isinstance(data, dict) or not data:
        return False

    symbol = data.get("symbol")
    price = data.get("currentPrice") or data.get("regularMarketPrice")

    if not isinstance(symbol, str) or symbol.upper() != ticker.upper():
        return False

    if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
        return False

    if data.get("source") != "alpha_vantage":
        company_name = data.get("longName") or data.get("shortName")

        if not isinstance(company_name, str) or not company_name.strip():
            return False

    return True

async def alpha_vantage_get_stock_info(ticker: str):

    symbol = normalize_alpha_symbol(ticker)

    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": symbol,
        "apikey": ALPHA_VANTAGE_API_KEY
    }

    async with httpx.AsyncClient(timeout=20) as http:
        response = await http.get(ALPHA_VANTAGE_URL,params=params)

        response.raise_for_status()
        data = response.json()

    if "Error Message" in data or "Note" in data or "Information" in data:
        raise ValueError(f"Alpha Vantage error: {data}")

    quote = data.get("Global Quote")

    if not quote:
        raise ValueError(f"No quote available for {ticker}: {data}")


    normalized_data = {
        "symbol": ticker,
        "currentPrice": float(quote["05. price"]),
        "regularMarketPrice": float(quote["05. price"]),
        "regularMarketPreviousClose": float(quote["08. previous close"]),
        "regularMarketChange": float(quote["09. change"]),
        "regularMarketChangePercent": float(
            quote["10. change percent"].replace("%", "")
        ),
        "regularMarketVolume": int(quote["06. volume"]),
        "currency": "INR" if ticker.endswith((".NS", ".BO")) else "USD",
        "exchange": "NSI" if ticker.endswith(".NS") else (
            "BSE" if ticker.endswith(".BO") else "NMS"
        ),
        "source": "alpha_vantage"
    }

    return normalized_data

async def get_stock_info(ticker):
    try:
        async with client:
            response=await client.call_tool(
                "get_stock_info",
                {"ticker":ticker}
            )
            text=response.content[0].text
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                raise ValueError(
                    f"Yahoo Finance MCP returned invalid JSON for {ticker}: {text}"
                )
            if not is_valid_stock_info(data, ticker):
                raise ValueError(
                    f"Unexpected stock info response for {ticker}: {data}"
                )

            return data

    except Exception as e:
        print(f"Yahoo finance MCP Failed: {e}")

    try:
        data=await alpha_vantage_get_stock_info(ticker)
        if not is_valid_stock_info(data, ticker):
            raise ValueError(f"Invalid Alpha Vantage response for {ticker}")

        return data
    except Exception as e:
        print(f"Alpha Vantage error: {e}")

    raise ValueError("All stock information providers failed!")

async def alpha_vantage_get_news(ticker: str):

    symbol = ticker.upper()

    params = {
        "function": "NEWS_SENTIMENT",
        "tickers": symbol,
        "sort": "LATEST",
        "limit": 10,
        "apikey": ALPHA_VANTAGE_API_KEY
    }

    async with httpx.AsyncClient(timeout=20) as http:

        response = await http.get(ALPHA_VANTAGE_URL,params=params)
        response.raise_for_status()
        data = response.json()


    if "Error Message" in data:
        raise ValueError(data["Error Message"])

    if "Note" in data or "Information" in data:
        raise ValueError(data.get("Note") or data.get("Information"))

    feed = data.get("feed")

    if not isinstance(feed, list):
        raise ValueError(f"Invalid Alpha Vantage news response: {data}")

    news = []

    for article in feed:

        news.append({
            "title": article.get("title", ""),
            "summary": article.get("summary", ""),
            "url": article.get("url", ""),
            "published_at": article.get("time_published", ""),
            "source": article.get("source", ""),
            "sentiment": article.get(
                "overall_sentiment_label", ""
            ),
            "sentiment_score": article.get(
                "overall_sentiment_score"
            )
        })

    return news

async def get_news(ticker: str):
    try:
        async with client:
            result = await client.call_tool(
                "get_yahoo_finance_news",
                {"ticker": ticker}
            )

            raw=result.content[0].text
            articles = raw.split("Title: ")[1:]
            news = []
            for article in articles[:10]:
                lines = article.splitlines()
                title = lines[0].strip()
                summary = ""
                url = ""
                for line in lines:
                    if line.startswith("Summary: "):
                        summary = line.replace("Summary: ", "", 1).strip()
                    elif line.startswith("URL: "):
                        url = line.replace("URL: ", "", 1).strip()
                news.append({
                    "title": title,
                    "summary": summary,
                    "url": url
                })
            if not news:
                raise ValueError("Yahoo returned empty news")

            return news
    except Exception as e:
        print(f"Yahoo finance MCP Failed: {e}")

    try:

        news = await alpha_vantage_get_news(ticker)

        if not news:
            raise ValueError(f"Alpha Vantage returned no news for {ticker}")

        print(f"Using Alpha Vantage news for {ticker}")
        return news

    except Exception as e:
        print(f"Alpha Vantage news failed for {ticker}: {e}")

    raise ValueError("All news providers failed!")


async def get_recom_info(ticker):
    async with client:
        response=await client.call_tool(
            "get_recommendations",
            {"ticker": ticker,"recommendation_type":"recommendation"}
        )
        return response.content[0].text
