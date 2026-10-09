from fastapi import FastAPI,UploadFile,File,Form
from database.queries import *
from fintel.notification_engine.processor import process_user

from fintel.image_handler.retrieve_stocks import extract_from_portfolio,normalise_stocks
from fintel.qna_agent.QNA import qna
from fintel.qna_agent.memory_manager import add_memory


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

@app.get("/health")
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



