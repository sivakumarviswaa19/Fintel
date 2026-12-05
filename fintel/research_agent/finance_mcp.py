from fastmcp import Client
from pathlib import Path
import os
import json
import httpx

SERVER_PATH = Path(__file__).parent / "yahoo-finance-mcp" / "server.py"
yahoo_client = Client(SERVER_PATH)

INDIAN_API_KEY = os.getenv("INDIAN_API_KEY")
INDIAN_API_BASE_URL = os.getenv("INDIAN_API_BASE_URL", "https://stock.indianapi.in")
TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY")
TWELVE_DATA_BASE_URL = "https://api.twelvedata.com"
HTTP_TIMEOUT = 25

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY4")
TAVILY_BASE_URL = "https://api.tavily.com"


def is_indian_ticker(ticker: str) -> bool:
    ticker = ticker.upper().strip()
    return ticker.endswith((".NS", ".BO"))


def indian_api_symbol(ticker: str) -> str:
    return ticker.upper().strip().removesuffix(".NS").removesuffix(".BO")


def twelve_data_symbol(ticker: str) -> str:
    return ticker.upper().strip()


def _require_key(value: str | None, name: str) -> str:
    if not value:
        raise RuntimeError(f"Missing {name} environment variable")
    return value


async def _get_json(url: str, *, headers=None, params=None):
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as http:
        response = await http.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

    if not isinstance(data, (dict, list)):
        raise ValueError(f"Unexpected non-JSON-object response from {url}")
    if isinstance(data, dict) and data.get("status") == "error":
        raise ValueError(data.get("message") or str(data))
    if isinstance(data, dict) and data.get("code") and data.get("status") == "error":
        raise ValueError(data.get("message") or str(data))
    return data


async def get_tools():
    async with yahoo_client:
        result = await yahoo_client.list_tools()
    return [item.name for item in result]


async def indian_api_get_stock_info(ticker: str) -> dict:
    api_key = _require_key(INDIAN_API_KEY, "INDIAN_API_KEY")
    symbol = indian_api_symbol(ticker)
    data = await _get_json(
        f"{INDIAN_API_BASE_URL}/stock",
        headers={"x-api-key": api_key, "Accept": "application/json"},
        params={"name": symbol},
    )

    if not isinstance(data, dict) or not data:
        raise ValueError(f"IndianAPI returned empty stock information for {ticker}")

    current_prices = data.get("currentPrice") or {}
    exchange = "BSE" if ticker.upper().endswith(".BO") else "NSE"
    price = current_prices.get(exchange) or current_prices.get("NSE") or current_prices.get("BSE")
    if price is None:
        raise ValueError(f"IndianAPI response has no {exchange} price for {ticker}")

    previous_close = data.get("previousClose") or data.get("previous_close")
    change_percent = data.get("percentChange")
    normalized = {
        "symbol": ticker.upper(),
        "shortName": data.get("companyName") or symbol,
        "longName": data.get("companyName") or symbol,
        "currentPrice": float(price),
        "regularMarketPrice": float(price),
        "regularMarketPreviousClose": float(previous_close) if previous_close is not None else None,
        "regularMarketChangePercent": float(change_percent) if change_percent is not None else None,
        "currency": "INR",
        "exchange": exchange,
        "source": "indian_api",
        "yearHigh": float(data["yearHigh"]) if data.get("yearHigh") is not None else None,
        "yearLow": float(data["yearLow"]) if data.get("yearLow") is not None else None,
        "raw": data,
    }
    return normalized


async def indian_api_get_price_history(ticker: str, period: str = "1yr") -> list:
    api_key = _require_key(INDIAN_API_KEY, "INDIAN_API_KEY")
    symbol = indian_api_symbol(ticker)
    data = await _get_json(
        f"{INDIAN_API_BASE_URL}/historical_data",
        headers={"x-api-key": api_key, "Accept": "application/json"},
        params={"stock_name": symbol, "period": period, "filter": "price"},
    )

    datasets = data.get("datasets", []) if isinstance(data, dict) else []
    price_dataset = next(
        (item for item in datasets if str(item.get("metric", "")).lower() == "price"),
        datasets[0] if datasets else None,
    )
    if not price_dataset:
        raise ValueError(f"IndianAPI returned no price history for {ticker}: {data}")

    history = []
    for point in price_dataset.get("values", []):
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            continue
        date, close = point[0], point[1]
        if close is None:
            continue
        history.append({
            "Date": date,
            "Open": None,
            "High": None,
            "Low": None,
            "Close": float(close),
            "Volume": None,
        })

    if not history:
        raise ValueError(f"IndianAPI returned an empty price series for {ticker}")
    return history


async def indian_api_get_news(ticker: str) -> list:
    """Use the recentNews section included in IndianAPI's /stock response."""
    api_key = _require_key(INDIAN_API_KEY, "INDIAN_API_KEY")
    symbol = indian_api_symbol(ticker)
    data = await _get_json(
        f"{INDIAN_API_BASE_URL}/stock",
        headers={"x-api-key": api_key, "Accept": "application/json"},
        params={"name": symbol},
    )
    print("[NEWS DEBUG] Response keys:", list(data.keys()))
    print("[NEWS DEBUG] Recent news type:", type(data.get("recentNews")))
    print("[NEWS DEBUG] Recent news count:", len(data.get("recentNews", [])))
    print("[NEWS DEBUG] First article:", data.get("recentNews", [])[:1])
    articles = data.get("recentNews", []) if isinstance(data, dict) else []
    if not isinstance(articles, list) or not articles:
        raise ValueError(f"IndianAPI returned no recent news for {ticker}")

    news = []
    for article in articles[:10]:
        if not isinstance(article, dict):
            continue
        news.append({
            "title": article.get("title") or article.get("headline") or "",
            "summary": article.get("summary") or article.get("description") or "",
            "url": article.get("url") or article.get("link") or "",
            "published_at": article.get("publishedAt") or article.get("date") or "",
            "source": article.get("source") or "",
        })
    if not news:
        raise ValueError(f"IndianAPI returned no usable news for {ticker}")
    return news

async def tavily_get_news(ticker: str) -> list:
    api_key = _require_key(TAVILY_API_KEY, "TAVILY_API_KEY")

    data = await _get_json(
        f"{TAVILY_BASE_URL}/search",
        params=None,
    ) if False else None

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as http:
        response = await http.post(
            f"{TAVILY_BASE_URL}/search",
            json={
                "api_key": api_key,
                "query": f"{ticker} stock company latest news",
                "topic": "news",
                "search_depth": "basic",
                "max_results": 10,
                "include_answer": False,
            },
        )
        response.raise_for_status()
        data = response.json()

    results = data.get("results", [])

    news = []
    for article in results:
        if not isinstance(article, dict):
            continue

        news.append({
            "title": article.get("title") or "",
            "summary": article.get("content") or "",
            "url": article.get("url") or "",
            "published_at": article.get("published_date") or "",
            "source": article.get("url", ""),
        })

    if not news:
        raise ValueError(f"Tavily returned no news for {ticker}")

    return news


async def twelve_data_get_stock_info(ticker: str) -> dict:
    api_key = _require_key(TWELVE_DATA_API_KEY, "TWELVE_DATA_API_KEY")
    data = await _get_json(
        f"{TWELVE_DATA_BASE_URL}/quote",
        params={"symbol": twelve_data_symbol(ticker), "apikey": api_key},
    )
    if not isinstance(data, dict) or not data.get("close"):
        raise ValueError(f"Twelve Data returned no quote for {ticker}: {data}")

    price = float(data["close"])
    previous_close = data.get("previous_close")
    change = data.get("change")
    change_percent = data.get("percent_change")
    return {
        "symbol": ticker.upper(),
        "shortName": data.get("name") or ticker.upper(),
        "longName": data.get("name") or ticker.upper(),
        "currentPrice": price,
        "regularMarketPrice": price,
        "regularMarketPreviousClose": float(previous_close) if previous_close is not None else None,
        "regularMarketChange": float(change) if change is not None else None,
        "regularMarketChangePercent": float(change_percent) if change_percent is not None else None,
        "regularMarketVolume": int(data["volume"]) if data.get("volume") not in (None, "") else None,
        "currency": data.get("currency") or "USD",
        "exchange": data.get("exchange") or "NASDAQ",
        "source": "twelve_data",
        "raw": data,
    }


async def twelve_data_get_price_history(ticker: str, interval: str = "1day", outputsize: int = 500) -> list:
    api_key = _require_key(TWELVE_DATA_API_KEY, "TWELVE_DATA_API_KEY")
    data = await _get_json(
        f"{TWELVE_DATA_BASE_URL}/time_series",
        params={
            "symbol": twelve_data_symbol(ticker),
            "interval": interval,
            "outputsize": outputsize,
            "apikey": api_key,
        },
    )
    values = data.get("values", []) if isinstance(data, dict) else []
    if not values:
        raise ValueError(f"Twelve Data returned no historical data for {ticker}: {data}")

    return [{
        "Date": row.get("datetime"),
        "Open": float(row["open"]) if row.get("open") not in (None, "") else None,
        "High": float(row["high"]) if row.get("high") not in (None, "") else None,
        "Low": float(row["low"]) if row.get("low") not in (None, "") else None,
        "Close": float(row["close"]) if row.get("close") not in (None, "") else None,
        "Volume": int(float(row["volume"])) if row.get("volume") not in (None, "") else None,
    } for row in values]


def _parse_yahoo_tool_response(response, ticker: str):
    if not response.content:
        raise ValueError(f"Yahoo MCP returned no content for {ticker}")
    raw = response.content[0].text
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(f"Yahoo MCP returned invalid JSON for {ticker}: {raw}")


def _valid_price_info(data: dict) -> bool:
    if not isinstance(data, dict) or not data:
        return False
    price = data.get("currentPrice") or data.get("regularMarketPrice")
    name = data.get("longName") or data.get("shortName")
    return isinstance(price, (int, float)) and not isinstance(price, bool) and price > 0 and bool(name)


async def get_stock_info(ticker: str):
    try:
        async with yahoo_client:
            response = await yahoo_client.call_tool("get_stock_info", {"ticker": ticker})
        data = _parse_yahoo_tool_response(response, ticker)
        if not _valid_price_info(data):
            raise ValueError(f"Yahoo returned incomplete stock information for {ticker}")
        data.setdefault("source", "yahoo_finance_mcp")
        return data
    except Exception as e:
        print(f"[YAHOO STOCK INFO FAILED] {ticker}: {type(e).__name__}: {e}")

    try:
        if is_indian_ticker(ticker):
            data = await indian_api_get_stock_info(ticker)
        else:
            data = await twelve_data_get_stock_info(ticker)
        if not _valid_price_info(data):
            raise ValueError(f"Fallback provider returned incomplete stock information for {ticker}")
        print(f"[FALLBACK STOCK INFO SUCCESS] {ticker}: {data.get('source')}")
        return data
    except Exception as e:
        provider = "IndianAPI" if is_indian_ticker(ticker) else "Twelve Data"
        print(f"[{provider.upper()} STOCK INFO FAILED] {ticker}: {type(e).__name__}: {e}")
        raise ValueError(f"Yahoo and {provider} both failed to retrieve stock information for {ticker}") from e


async def get_price_history(ticker: str):
    try:
        async with yahoo_client:
            response = await yahoo_client.call_tool("get_historical_stock_prices", {"ticker": ticker})
        data = _parse_yahoo_tool_response(response, ticker)
        if not isinstance(data, list) or not data:
            raise ValueError(f"Yahoo returned empty history for {ticker}")
        return data
    except Exception as e:
        print(f"[YAHOO PRICE HISTORY FAILED] {ticker}: {type(e).__name__}: {e}")

    try:
        if is_indian_ticker(ticker):
            data = await indian_api_get_price_history(ticker)
        else:
            data = await twelve_data_get_price_history(ticker)
        print(f"[FALLBACK PRICE HISTORY SUCCESS] {ticker}: {len(data)} rows")
        return data
    except Exception as e:
        provider = "IndianAPI" if is_indian_ticker(ticker) else "Twelve Data"
        print(f"[{provider.upper()} PRICE HISTORY FAILED] {ticker}: {type(e).__name__}: {e}")
        raise ValueError(f"Yahoo and {provider} both failed to retrieve price history for {ticker}") from e


async def get_news(ticker: str):
    try:
        async with yahoo_client:
            result = await yahoo_client.call_tool("get_yahoo_finance_news", {"ticker": ticker})
        if not result.content:
            raise ValueError(f"Yahoo returned no news content for {ticker}")
        raw = result.content[0].text
        articles = raw.split("Title: ")[1:]
        news = []
        for article in articles[:10]:
            lines = article.splitlines()
            if not lines:
                continue
            item = {"title": lines[0].strip(), "summary": "", "url": ""}
            for line in lines:
                if line.startswith("Summary: "):
                    item["summary"] = line.removeprefix("Summary: ").strip()
                elif line.startswith("URL: "):
                    item["url"] = line.removeprefix("URL: ").strip()
            news.append(item)
        if not news:
            raise ValueError(f"Yahoo returned empty news for {ticker}")
        return news
    except Exception as e:
        print(f"[YAHOO NEWS FAILED] {ticker}: {type(e).__name__}: {e}")


    if is_indian_ticker(ticker):
        try:
            news = await indian_api_get_news(ticker)
            print(f"[FALLBACK NEWS SUCCESS] {ticker}: IndianAPI")
            return news
        except Exception as e:
            print(f"[INDIANAPI NEWS FAILED] {ticker}: {type(e).__name__}: {e}")
            raise ValueError(f"Yahoo and IndianAPI both failed to retrieve news for {ticker}") from e

    try:
        news=await tavily_get_news(ticker)
        print(f"FALLBACK NEWS SUCCESS! {ticker}")
        return news
    except Exception as e:
        print(f"[TAVILY NEWS FAILED] {ticker}: {type(e).__name__}: {e}")

        raise ValueError(f"Yahoo and Tavily both failed to retrieve news for {ticker}") from e



async def get_recom_info(ticker: str):

    async with yahoo_client:
        response = await yahoo_client.call_tool(
            "get_recommendations",
            {"ticker": ticker, "recommendation_type": "recommendation"},
        )
    if not response.content:
        raise ValueError(f"Yahoo returned no recommendations for {ticker}")
    return response.content[0].text
