from langchain_openai import ChatOpenAI

import json


from dotenv import load_dotenv
load_dotenv()
import os

from urllib.parse import urlparse #for domain

from tavily import TavilyClient
tavily_client = TavilyClient(os.getenv("TAVILY_API_KEY"))


llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

from fintel.research_agent.finance_mcp import get_stock_info,get_price_history,get_news,get_recom_info

async def get_price(ticker):
    """Collects info about the stock price for given ticker"""

    keys = [
        "currentPrice",
        "regularMarketPreviousClose",
        "regularMarketChangePercent",
        "regularMarketDayHigh",
        "regularMarketDayLow",
        "fiftyTwoWeekHigh",
        "fiftyTwoWeekLow",
        "marketCap",
        "currency",
        "shortName",
        "website",
        "sector",
        "industry",
    ]

    data=await get_stock_info(ticker)

    stock_info = {
        key: data.get(key)
        for key in keys
    }

    return stock_info

async def get_news_articles(ticker):
    """Collects info about the news articles for given ticker"""

    news_articles = await get_news(ticker)
    return news_articles

async def get_price_history_info(ticker):
    """Collects info about the price history for given ticker"""

    raw_history = await get_price_history(ticker)

    history = [
        {
            "date": item["Date"],
            "open": item["Open"],
            "high": item["High"],
            "low": item["Low"],
            "close": item["Close"],
            "volume": item["Volume"]
        }
        for item in raw_history
    ]

    return history

async def search_company_announcements(ticker):
    """Collects info about the company for given ticker"""

    stock_info=await get_stock_info(ticker)

    name=stock_info["shortName"]
    website=stock_info["website"]

    domain=urlparse(website).netloc

    response=tavily_client.search(
        query=f"{name} Latest company announcements",
        include_domains=[domain],
        time_range="week",
        max_results=5,
        search_depth="advanced"
    )

    return response["results"]

async def get_analyst_info(ticker):
    """Collects info about the recommendations for given ticker"""

    return await get_recom_info(ticker)

def research_gatherer(ticker,stock_info,analyst_info,company_announcements,price_history_info,news_articles):
    """Gathers the info to create a meaningful summary"""

    RESEARCH_PROMPT = f"""
    You are the Research Synthesis Agent for Fintel. Summarize what happened to a
    stock recently using ONLY the evidence below. Your output feeds a verification
    agent, so be brief and precise. You do not give investment advice.

    RULES
    1. Use only supplied evidence. If something is missing, leave it out or list it
       under data_gaps. Do not fill gaps from your own knowledge.
    2. Attribute news and analyst claims to their source. They are not facts.
    3. Never claim causation. Use "coincided with" or "may have contributed".
    4. Official company sources outrank news; news outranks commentary.
    5. Include only material items. Skip duplicates, generic market talk, and
       promotional content.

    LIMITS (strict)
    - findings: max 5
    - hypotheses: max 2, one sentence each; do not restate findings
    - claims_to_verify: max 4, ranked by importance
    - data_gaps: max 3, under 12 words each
    - summary: max 3 sentences
    - Mention each fact once, in one place only.

    INPUT
    Ticker: {ticker}
    Price snapshot and stats: {stock_info}
    Recent price history: {price_history_info}
    News: {news_articles}
    Company announcements: {company_announcements}
    Analyst ratings: {analyst_info}

    OUTPUT: return only valid JSON in this structure:
    {{
      "ticker": "...",
      "summary": "...",
      "findings": [
        {{"claim": "...", "type": "price|company|news|analyst",
          "source": "...", "url": "... or null",
          "status": "data|official|reported", "confidence": "high|medium|low"}}
      ],
      "hypotheses": ["..."],
      "analyst_view": "one sentence on formal rating or target changes, or null",
      "claims_to_verify": ["..."],
      "data_gaps": ["..."]
    }}

    "analyst_view" covers only formal ratings or target changes from analysts or
    brokerages. TV commentators and pundits go in findings as news.
    """

    response=llm.invoke(RESEARCH_PROMPT).content.strip()

    response=response.replace("```json","").replace("```","")
    return json.loads(response)

