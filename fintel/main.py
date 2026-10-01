from fastapi import FastAPI

app=FastAPI()

@app.get("/")
async def home():
    return "Hey there! Welcome to the backend of Fintel Finance agent!"