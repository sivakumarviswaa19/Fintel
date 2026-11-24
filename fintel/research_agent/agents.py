from langchain_openai import ChatOpenAI

import json


from dotenv import load_dotenv
load_dotenv()
import os

from urllib.parse import urlparse #for domain

from fintel.web_search.search_tool import web_search
from fintel.web_search.research_cleaner import clean_web_search

from tavily import TavilyClient
tavily_client = TavilyClient(os.getenv("TAVILY_API_KEY1"))


llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

from fintel.research_agent.finance_mcp import get_stock_info,get_price_history,get_news,get_recom_info

'''async def get_price(ticker):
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
    return news_articles'''

import logging
import time

logger = logging.getLogger(__name__)

async def get_price(ticker):
    """Collects info about the stock price for given ticker"""

    logger.info("[FINTEL] Starting price retrieval for %s", ticker)
    start = time.perf_counter()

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

    try:
        logger.info("[FINTEL] Calling Yahoo Finance MCP for %s", ticker)

        data = await get_stock_info(ticker)

        logger.info(
            "[FINTEL] MCP response received for %s | type=%s | keys=%s",
            ticker,
            type(data).__name__,
            list(data.keys()) if isinstance(data, dict) else "N/A"
        )

        stock_info = {
            key: data.get(key)
            for key in keys
        }

        logger.info(
            "[FINTEL] Price retrieval successful | ticker=%s | price=%s | elapsed=%.2fs",
            ticker,
            stock_info["currentPrice"],
            time.perf_counter() - start
        )

        return stock_info

    except Exception:
        logger.exception(
            "[FINTEL] Price retrieval FAILED | ticker=%s | elapsed=%.2fs",
            ticker,
            time.perf_counter() - start
        )
        raise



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
    website=stock_info.get("website")
    query = f"{ticker} {name} latest company announcements"
    web_output = await web_search(
        f"{ticker} {name} latest company announcements"
    )

    response = clean_web_search(web_output,query)
    return response

async def get_analyst_info(ticker):
    """Collects info about the recommendations for given ticker"""

    return await get_recom_info(ticker)

def research_gatherer(ticker,stock_info,analyst_info,company_announcements,price_history_info,news_articles):
    """Gathers the info to create a meaningful summary"""

    RESEARCH_PROMPT = f"""
    You are the Research Synthesis Agent for Fintel, a verified portfolio intelligence system.

    Your job is to summarize what happened to a stock recently using ONLY the evidence supplied
    below. Your output will be passed to a Verification Agent, so every finding must contain
    both a precise claim and the evidence that supports that claim.

    You do not give investment advice.

    --------------------------------------------------
    RULES
    --------------------------------------------------

    1. Use ONLY the supplied evidence.
       - Do not use your own knowledge.
       - Do not fill missing information from memory.
       - If information is unavailable, put it under data_gaps or claims_to_verify.

    2. Every finding MUST contain explicit supporting evidence.
       - "claim" = what you are asserting.
       - "evidence" = the specific information from the supplied inputs that supports the claim.
       - Do not simply repeat the source name as evidence.
       - Evidence should contain the relevant number, date, statement, or observation whenever
         available.

    3. Attribute news and analyst claims to their source.
       - Reported statements are not automatically facts.
       - Clearly distinguish company-provided information, market data, and third-party claims.

    4. Never claim causation unless the supplied evidence explicitly establishes it.
       - Prefer "coincided with", "was reported alongside", or "may have contributed".
       - Do not turn temporal correlation into causation.

    5. Source hierarchy:
       - Official company sources / filings > reputable news sources > analyst/commentary sources.
       - Do not treat commentary as an established fact.

    6. Include only material and relevant information.
       - Skip duplicates.
       - Skip generic market commentary.
       - Skip promotional content.
       - Do not repeat the same fact across multiple sections.

    7. Do not invent URLs.
       - Use the supplied URL when available.
       - Otherwise return null.

    --------------------------------------------------
    FINDINGS
    --------------------------------------------------

    For every finding, provide:

    - claim: the precise factual statement
    - evidence: the specific supplied evidence supporting the claim
    - type: price | company | news | analyst
    - source: source of the evidence
    - url: supplied source URL or null
    - status: data | official | reported
    - confidence: high | medium | low

    The evidence field is especially important because the Verification Agent will use it
    to determine whether the claim is actually supported.

    Example:

    {{
      "claim": "AAPL closed at $330.32 on October 1.",
      "evidence": "The supplied price snapshot reports an October 1 closing price of $330.32 and a previous close of $333.02.",
      "type": "price",
      "source": "Supplied price snapshot and history",
      "url": null,
      "status": "data",
      "confidence": "high"
    }}

    --------------------------------------------------
    LIMITS
    --------------------------------------------------

    - findings: maximum 5
    - hypotheses: maximum 2
    - each hypothesis: maximum 1 sentence
    - claims_to_verify: maximum 4, ranked by importance
    - data_gaps: maximum 3
    - each data_gap: under 12 words
    - summary: maximum 3 sentences
    - Mention each fact only once.

    --------------------------------------------------
    HYPOTHESES
    --------------------------------------------------

    Hypotheses are possible explanations or interpretations, NOT established facts.

    Do not repeat findings as hypotheses.

    Do not claim that an event caused a price movement unless the supplied evidence explicitly
    supports causation.

    --------------------------------------------------
    CLAIMS TO VERIFY
    --------------------------------------------------

    Use claims_to_verify for important questions or claims that cannot be established confidently
    from the supplied evidence.

    Examples:

    - Missing analyst rating or price-target information.
    - A potentially important company catalyst that requires additional research.
    - A reported sales forecast that requires confirmation from the original source.
    - A potential market or sector factor that was not included in the supplied evidence.

    Do not put ordinary findings here if their supplied evidence already supports them.

    --------------------------------------------------
    DATA GAPS
    --------------------------------------------------

    Use data_gaps for important information that was unavailable during research.

    Examples:

    - No news articles supplied.
    - Analyst ratings unavailable.
    - No earnings guidance supplied.

    Do not invent information to fill these gaps.

    --------------------------------------------------
    INPUT
    --------------------------------------------------

    Ticker: {ticker}

    Price snapshot and stats:
    {stock_info}

    Recent price history:
    {price_history_info}

    News:
    {news_articles}

    Company announcements:
    {company_announcements}

    Analyst ratings:
    {analyst_info}

    --------------------------------------------------
    OUTPUT
    --------------------------------------------------

    Return ONLY valid JSON in exactly this structure:

    {{
      "ticker": "...",

      "summary": "...",

      "findings": [
        {{
          "claim": "...",
          "evidence": "...",
          "type": "price|company|news|analyst",
          "source": "...",
          "url": "... or null",
          "status": "data|official|reported",
          "confidence": "high|medium|low"
        }}
      ],

      "hypotheses": [
        "..."
      ],

      "analyst_view": "one sentence on formal rating or target changes, or null",

      "claims_to_verify": [
        "..."
      ],

      "data_gaps": [
        "..."
      ]
    }}

    --------------------------------------------------
    ANALYST VIEW
    --------------------------------------------------

    "analyst_view" covers ONLY formal analyst or brokerage:

    - ratings
    - upgrades
    - downgrades
    - price-target changes

    Do not include TV commentators, pundits, or general market commentary in analyst_view.
    Those belong in findings as news or commentary when relevant.

    --------------------------------------------------
    CORE OBJECTIVE
    --------------------------------------------------

    Produce a concise, evidence-grounded research report where every finding can be independently
    checked by the Verification Agent.

    The Research Agent gathers and organizes evidence.

    The Verification Agent will later determine whether each claim is actually supported by
    that evidence.
    """

    response=llm.invoke(RESEARCH_PROMPT).content.strip()

    response=response.replace("```json","").replace("```","")
    return json.loads(response)

