from fastapi import FastAPI,UploadFile,File,Form
from fintel.main_workflow import fintel
from database.queries import *
from fintel.notification_engine.scheduler import combine_telegram_messages
from telegram import Bot
import os

from fintel.image_handler.retrieve_stocks import extract_from_portfolio,normalise_stocks
from fintel.qna_agent.QNA import qna
from fintel.qna_agent.memory_manager import add_memory

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
telegram_bot = Bot(token=TOKEN)

from pydantic import BaseModel

class ProcessRequest(BaseModel):
    user_id: str

class AskRequest(BaseModel):
    user_id: str
    question: str


app=FastAPI()

@app.get("/")
def home():
    return {"Hello! Welcome to the backend of the Portfolio assistant Fintel !"}

@app.post("/process")
async def process_stock(request: ProcessRequest):

    stocks=get_user_stocks(request.user_id)
    messages=[]

    for stock in stocks:
        ticker=stock["ticker"]
        result = await fintel.ainvoke({
            "user_id": request.user_id,
            "ticker": ticker
        })

        if result.get("should_notify"):
            messages.append(result.get("telegram_message_final"))

    combined = combine_telegram_messages(messages)


    if combined:
        telegram_id = get_telegram_id(request.user_id)
        if telegram_id:
            for batch in combined:
                await telegram_bot.send_message(
                    chat_id=telegram_id,
                    text=batch,
                    parse_mode="HTML"
                )

    return {
        "user_id": request.user_id,
        "messages": messages,
        "combined_message": combined
    }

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



