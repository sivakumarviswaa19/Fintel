from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()

import base64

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

    return response.output_text

def normalise_stocks(stocks_list):

    for stock in range(len(stocks_list)):
        item=stocks_list[stock]
        country=item["country"]
        exchange=item["exchange"]
        if country=="India" and exchange=="NSE":
            item["ticker"]=f'{item["ticker"]}.NS'
        elif country=="India" and exchange=="BSE":
            item["ticker"]=f'{item["ticker"]}.BO'
    return stocks_list