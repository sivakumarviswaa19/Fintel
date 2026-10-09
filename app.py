from fastapi import FastAPI,UploadFile,File,Form
from fastapi import BackgroundTasks
from database.queries import *
from fintel.notification_engine.processor import process_user

from fintel.image_handler.retrieve_stocks import extract_from_portfolio,normalise_stocks
from fintel.qna_agent.QNA import qna
from fintel.qna_agent.memory_manager import add_memory

from scheduler import run_fintel

from telegram_bot.bot import create_bot
from telegram import Update
telegram_bot = create_bot()

import os

from contextlib import asynccontextmanager

from pydantic import BaseModel

class ProcessRequest(BaseModel):
    user_id: str

class AskRequest(BaseModel):
    user_id: str
    question: str

@asynccontextmanager
async def lifespan(app:FastAPI):
    await telegram_bot.initialize()
    await telegram_bot.start()

    webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL")

    if webhook_url:
        result=await telegram_bot.bot.set_webhook(webhook_url)
        print("WEBHOOK SET:", result)

    yield

    await telegram_bot.stop()
    await telegram_bot.shutdown()
app=FastAPI(lifespan=lifespan)

@app.get("/")
def home():
    return {"Hello! Welcome to the backend of the Portfolio assistant Fintel !"}

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"Health": "OK!"}

@app.post("/process")
async def process_stock(request: ProcessRequest):

    result = await process_user(request.user_id)
    return result


@app.post("/upload")
async def user_portfolio(telegram_id:str=Form(...),file: UploadFile=File(...)):

    image_bytes=await file.read()

    user_id=get_user_from_telegram_id(telegram_id)
    if not user_id:
        return {
            "error": "User not found"
        }

    stock_list=extract_from_portfolio(image_bytes=image_bytes)
    stock_list=await normalise_stocks(stock_list)

    for stock in stock_list:
        add_stock(user_id,stock["ticker"])

    return {
        "user_id": user_id,
        "stocks": stock_list
    }

@app.post("/ask")
async def reply_to_user(askRequest:AskRequest):
    user_id=askRequest.user_id
    query=askRequest.question

    result=await qna(user_id,query)

    add_memory(user_id,query,result)

    return {
        "user_id": user_id,
        "query": query,
        "answer":result
    }

@app.post("/telegram/webhook")
async def telegram_webhook(update:dict):

    telegram_update = Update.de_json(update, telegram_bot.bot)
    await telegram_bot.process_update(telegram_update)

    return {"ok": True}

@app.post("/run-scheduler")
async def run_scheduler(background_tasks:BackgroundTasks):

    background_tasks.add_task(run_fintel)
    return {"status":"started!"}





