from fastmcp import Client
from pathlib import Path
import asyncio

import json

SERVER_PATH = (
    Path(__file__).parent
    / "yahoo-finance-mcp"
    / "server.py"
)

client=Client(SERVER_PATH)

async def get_tools():
    async with client:
        result=await client.list_tools()
        tool=[]
        for i in result:
            tool.append(i.name)
        return tool

async def get_price_history(ticker):
    async with client:

        response=await client.call_tool(
            "get_historical_stock_prices",
            {"ticker":ticker}
        )
        return json.loads(response.content[0].text)

async def get_stock_info(ticker):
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
        if not isinstance(data, dict):
            raise ValueError(
                f"Unexpected stock info response for {ticker}: {data}"
            )

        return data

async def get_news(ticker: str):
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
        return news

async def get_recom_info(ticker):
    async with client:
        response=await client.call_tool(
            "get_recommendations",
            {"ticker": ticker,"recommendation_type":"recommendation"}
        )
        return response.content[0].text
