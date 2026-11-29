from supabase import create_client
import os
from dotenv import load_dotenv
from datetime import datetime,timezone

load_dotenv()

supabase=create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

# -- Database SCHEMA --

"""
create table if not exists users(
  id uuid primary key default gen_random_uuid(),
  telegram_id bigint unique,
  created_at timestamptz default now()
);

create table if not exists watched_stocks(
  id uuid primary key,
  user_id uuid references users(id),
  ticker varchar(100) ,
  added_at timestamptz default now()
);

create table if not exists triggers(
  id uuid primary key,
  user_id uuid references users(id),
  ticker varchar(100),
  trigger_price numeric,
  condition varchar(200),
  active boolean,
  created_at timestamptz default now()
);

create table if not exists ticker_state(
  ticker varchar(100) primary key,
  last_price numeric,
  last_news_id varchar(100),
  last_filing_id varchar(100),
  last_checked_at timestamptz

);

create table if not exists verified_events(
  id uuid primary key,
  ticker varchar(100),
  event_type varchar(100),
  content jsonb,
  source varchar(100),
  verification_status varchar(100),
  created_at timestamptz default now()
);
"""

def create_user(telegram_id):
    data={"telegram_id": telegram_id}
    response=(supabase.table("users").insert(data).execute())
    return response.data

def get_all_users():
    response=(supabase.table("users").select("*").execute())
    return response.data

def get_user(telegram_id):
    result=(supabase.table("users").select("*").eq("telegram_id",telegram_id).execute())
    if not result.data:
        return None
    return result.data[0]

def get_user_from_telegram_id(telegram_id):
    response=(supabase.table("users").select("id").eq("telegram_id",telegram_id).execute())

    return response.data[0]["id"]

def get_telegram_id(user_id):

    response=(supabase.table("users").select("telegram_id").eq("id",user_id).execute())
    if not response.data:
        return None
    return response.data[0]["telegram_id"]

def add_stock(user_id,ticker):
    data={"user_id": user_id, "ticker": ticker}
    response=(supabase.table("watched_stocks").insert(data).execute())
    return response.data

def remove_stock(user_id,ticker):
    response=(supabase.table("watched_stocks").delete().eq("ticker",ticker).eq("user_id",user_id).select().execute())
    return response.data

def get_user_stocks(user_id):
    response=(supabase.table("watched_stocks").select("*").eq("user_id",user_id).execute())
    return response.data

def create_trigger(user_id,ticker,trigger_price,condition):
    data={
        "user_id": user_id,
        "ticker": ticker,
        "trigger_price": trigger_price,
        "condition": condition,
        "active":True,
        "is_triggered":False
    }
    response=(supabase.table("triggers").insert(data).execute())
    return response.data

def get_active_trigger_for_user(user_id):
    response=(supabase.table("triggers").select("*").eq("user_id",user_id).eq("active",True).execute())
    return response.data

def get_active_trigger_for_ticker(ticker):
    response=(supabase.table("triggers").select("*").eq("ticker",ticker).eq("active",True).execute())
    return response.data

def disable_trigger(trigger_id):
    data={"active":False}

    response=(supabase.table("triggers").update(data).eq("id",trigger_id).select("*").execute())
    return response.data

def get_ticker_state(user_id,ticker):
    response=(supabase.table("ticker_state").select("*").eq("user_id",user_id).eq("ticker",ticker).execute())
    if not response.data:
        return None

    return response.data[0]

def upsert_ticker_state(user_id, ticker, last_price, last_checked_at, price_timestamp):

    data = {
        "user_id": user_id,
        "ticker": ticker,
        "last_price": last_price,
        "last_checked_at": last_checked_at,
        "price_timestamp": price_timestamp
    }

    response = (supabase.table("ticker_state").upsert(data, on_conflict="user_id,ticker").execute())

    return response.data


def save_verified_event(ticker,event_type,content,source,verification_status):
    data={
        "ticker": ticker,
        "event_type": event_type,
        "content": content,
        "source": source,
        "verification_status": verification_status
    }
    response=(supabase.table("verified_events").insert(data).execute())
    return response.data

def get_verified_events(ticker):
    response=(supabase.table("verified_events").select("*").eq("ticker",ticker).execute())
    return response.data

def is_news_processed(user_id:str,ticker:str,news_article:str) -> bool:
    response=(supabase.table("processed_news").select("id").eq("user_id",user_id).eq("ticker",ticker).eq("article_id",news_article).limit(1).execute())

    return len(response.data)>0

def mark_news_processed(user_id:str,ticker:str,article_id:str):
    supabase.table("processed_news").upsert(
        {
            "user_id":user_id,
            "ticker": ticker,
            "article_id": article_id
        },
        on_conflict="user_id,ticker,article_id"
    ).execute()

def is_filing_processed(user_id,ticker,filing_id):

    response=(
        supabase.table("processed_filings").select("id").eq("user_id",user_id).eq("ticker",ticker).eq("filing_id",filing_id).limit(1).execute()
    )
    return len(response.data)>0

def mark_filing_processed(user_id,ticker,filing_id):

    supabase.table("processed_filings").upsert({
        "user_id":user_id,
        "ticker": ticker,
        "filing_id": filing_id

    },
        on_conflict="user_id,ticker,filing_id"
    ).execute()


def get_existing_events(user_id,ticker:str,event_key:str):
    response=(supabase.table("financial_events").select("*").eq("user_id",user_id).eq("ticker",ticker).eq("event_key",event_key).limit(1).execute())

    return response.data[0] if response.data else None

def claim_event(user_id,ticker,event_key,event):

    response=(supabase.rpc(
        "claim_financial_event",
        {
            "p_user_id":user_id,
            "p_ticker":ticker,
            "p_event_key":event_key,
            "p_event_type":event["event_type"],
            "p_event_stage":event["event_stage"]
        }
    ).execute())
    return response.data

def mark_event_notified(user_id,ticker,event_key):

    response=(supabase.table("financial_events").update({
        "status":"notified",
        "notified_at":datetime.now(timezone.utc).isoformat(),
    })
        .eq("user_id",user_id).eq("ticker",ticker).eq("event_key",event_key).eq("status","processing").execute()
    )
    return bool(response.data)

def mark_event_failed(user_id,ticker: str, event_key: str):

    response = (
        supabase.table("financial_events")
        .update({
            "status": "failed"
        })
        .eq("user_id",user_id).eq("ticker", ticker).eq("event_key", event_key).eq("status", "processing").execute())

    return bool(response.data)


def reset_trigger_state(trigger_id):
    response=(supabase.table("triggers").update({"is_triggered":False,"active":True}).eq("id",trigger_id).execute())

def mark_trigger_alerted(trigger_id):

    return (supabase.table("triggers").update({"is_triggered": True,"active":True}).eq("id", trigger_id).execute())




