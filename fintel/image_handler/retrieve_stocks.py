from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()
import json
import base64

import asyncio

import yfinance as yf
from fintel.web_search.search_tool import web_search
from fintel.web_search.research_cleaner import extract_ticker_from_search
import requests

client=OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def extract_from_portfolio(image_bytes):
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": """
                            Analyze this portfolio screenshot.
                            Extract every stock holding visible in the image.
                            Return ONLY JSON in this format:
                            {{
                                "holdings": [
                                    {{
                                        "company": "company name",
                                        "ticker": "ticker if explicitly visible, otherwise null",
                                        "country":"country of the company/security, otherwise null",
                                        "exchange":"stock exchange if explicitly identifiable, otherwise null"
                                    }}
                                ]
                            }}
                            Rules:
                            1. Extract every visible stock holding.
                            2. Do not invent ticker symbols.
                            3. If the ticker is not visible, return null.
                            4. Identify the country and exchange only when they can be reliably determined from the image.
                            5. Do not guess the exchange.
                            6. For Indian stocks, distinguish between NSE and BSE when the exchange is identifiable.
                            7. For US stocks, identify the relevant exchange such as NASDAQ or NYSE when identifiable.
                            8. Preserve the ticker exactly as shown in the image.
                            9. Do not add exchange suffixes such as .NS or .BO. Those will be added later by the application.
                            """
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/png;base64,{image_base64}"
                    }
                ]
            }
        ]
    )
    result = json.loads(response.output_text)
    return result["holdings"]

async def resolve_ticker(company_name,country,exchange):

    query = f"{company_name} {country} {exchange} stock ticker symbol"
    result = await web_search(query)

    output=extract_ticker_from_search(company_name,country,exchange,result["results"])
    return output["yahoo_ticker"]



async def normalise_stocks(stocks_list):

    for stock in range(len(stocks_list)):
        item=stocks_list[stock]
        company=item["company"]
        ticker=item["ticker"]

        country = item["country"]
        exchange = item["exchange"]

        print(company, ticker, country, exchange)
        if not ticker:
            ticker = await resolve_ticker(company,country,exchange)
        if not ticker:
            continue
        if country=="India":
            ticker=f"{ticker}.NS"

        item["ticker"] = ticker

    return stocks_list




