from supabase import create_client
import os
from dotenv import load_dotenv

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
        "active":True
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

def get_ticker_state(ticker):
    response=(supabase.table("ticker_state").select("*").eq("ticker",ticker).execute())
    if not response.data:
        return None

    return response.data[0]

def upsert_ticker_state(ticker,last_price,last_news_id,last_filing_id,last_checked_at):
    is_check=(supabase.table("ticker_state").select("*").eq("ticker",ticker).execute())
    data = {
        "ticker": ticker,
        "last_price": last_price,
        "last_news_id": last_news_id,
        "last_filing_id": last_filing_id,
        "last_checked_at": last_checked_at
    }
    if is_check.data:
        response=(supabase.table("ticker_state").update(data).eq("ticker",ticker).execute())
        return response.data
    else:
        response=(supabase.table("ticker_state").insert(data).execute())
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









