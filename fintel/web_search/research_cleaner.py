from langchain_openai import ChatOpenAI
import json

from dotenv import load_dotenv
load_dotenv()
import os

llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

def clean_web_search(web_result):

    query=web_result["query"]

    cleaning_prompt = f"""
    You are a web research evidence extraction agent.

    Your task is to clean and structure the raw web search results provided below.
    ORIGINAL QUERY: {query}
    RAW WEB SEARCH OUTPUT:
    {web_result}

    Your responsibilities:

    1. Extract only information that is explicitly present in the search results.
    2. Remove irrelevant, duplicate, promotional, or low-information content.
    3. Preserve important facts, numbers, dates, names, and statements exactly.
    4. Keep the original source URL for every extracted fact.
    5. Do NOT add information that is not present in the supplied results.
    6. Do NOT infer causation or draw conclusions from the evidence.
    7. Do NOT verify whether a claim is true. Your job is only to extract and organize evidence.
    8. Prefer primary or authoritative sources when multiple sources contain the same information.
    9. If multiple sources support the same fact, keep the strongest relevant sources.
    10. If the search results do not contain useful evidence, return an empty evidence list.
    11. Clearly separate factual evidence from opinions, predictions, or speculation.
    12. Keep the output concise and avoid repeating the same information.

    Return ONLY valid JSON in exactly this structure:

    {{
        "query": "original search query",
        "evidence": [
            {{
                "fact": "Specific factual statement extracted from the source",
                "source": "Source or publication name",
                "url": "Source URL",
                "source_type": "official | filing | news | analyst | other"
            }}
        ],
        "data_gaps": [
            "Important information that the search results did not provide"
        ]
    }}
    """

    response=llm.invoke(cleaning_prompt).content
    response=response.replace("```json","").replace("```","").strip()
    return json.loads(response)

