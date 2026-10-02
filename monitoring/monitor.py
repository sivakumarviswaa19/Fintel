from database.queries import *
from fintel.research_agent.finance_mcp import *
import datetime
import asyncio

def has_price_changed(old_state,current_price):

    if old_state==[]:
        return True
    old_price=old_state["last_price"]
    if current_price!=old_price:
        return True
    return False

def has_news_changed(old_state,current_news_id):
    if old_state==[]:
        return True
    if old_state["last_news_id"]!=current_news_id:
        return True
    return False

def has_filing_changed(old_state,current_filing_id):
    if old_state==[]:
        return True
    if old_state["last_filing_id"]!=current_filing_id:
        return True
    return False

def detect_changes(old_state,current_news_id,current_filing_id,current_price):
    if old_state==[]:
        return {
            "price_changed":True,
            "news_changed":True,
            "filing_changed":True
        }
    else:
        return {
            "price_changed":has_price_changed(old_state,current_price),
            "news_changed":has_news_changed(old_state,current_news_id),
            "filing_changed":has_filing_changed(old_state,current_filing_id)

        }

def update_ticker_state(ticker,current_price,current_news_id,current_filing_id,current_checked_at):

    data={
        "ticker": ticker,
        "last_price": current_price,
        "last_news_id": current_news_id,
        "last_filing_id": current_filing_id,
        "last_checked_at": current_checked_at

    }

    response=(supabase.table("ticker_state").update(data).eq("ticker",ticker).execute())
    return response.data

async def get_current_state(ticker):

    stock_info=await get_stock_info(ticker)
    current_price=stock_info["lastPrice"]

    news=await get_news(ticker)
    if not news:
        current_news_id=None
    else:
        current_news_id=news[0]["url"]

    current_filing_id=None
    return current_price,current_news_id,current_filing_id

async def process_ticker(ticker):
    old_state=get_ticker_state(ticker)

    current_price,current_news_id,current_filing_id=await get_current_state(ticker)

    updated=detect_changes(old_state,current_news_id,current_filing_id,current_price)

    update_ticker_state(ticker,current_price,current_news_id,current_filing_id,datetime.datetime.now())









