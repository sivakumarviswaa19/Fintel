from fastapi import FastAPI
from fintel.main_workflow import fintel
from database.queries import *
from fintel.notification_engine.scheduler import combine_telegram_messages
from telegram import Bot
import os

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
telegram_bot = Bot(token=TOKEN)

from pydantic import BaseModel

class ProcessRequest(BaseModel):
    user_id: str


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