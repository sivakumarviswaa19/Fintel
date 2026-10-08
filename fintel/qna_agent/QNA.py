import json
from fintel.qna_agent.context_retriever import retrieve_context
from fintel.research_agent.workflow import research_agent
from fintel.verification_agent.workflow import verifier_agent
from langchain_openai import ChatOpenAI

from dotenv import load_dotenv
load_dotenv()
import os

llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

def needs_research(query,context):
    prompt = f"""

        You are a routing agent for Fintel.
        Determine whether answering the user's question requires
        fresh external financial research.

        USER QUESTION:
        {query}

        AVAILABLE CONTEXT:
        {context}

        Return ONLY valid JSON:

        {{
            "needs_research": true
        }}

        Set true when:
        - the question asks why something happened
        - the question asks about recent/current news
        - the question asks about current market conditions
        - the available context is insufficient
        - answering requires information outside the provided context

        Set false when:
        - the user asks for the current price of a stock in their portfolio
        - the user asks about stored ticker state such as current price or previous price
        - the user asks about their triggers
        - the user asks about their portfolio holdings
        
        Do NOT classify a current-price question as requiring research
        when the ticker is present in the user's portfolio context.
        """
    response = llm.invoke(prompt).content.strip()
    return json.loads(response)["needs_research"]

def identify_ticker(query, stocks):

    prompt = f"""
    Identify which stock from the user's portfolio the question refers to.
    USER QUESTION:
    {query}

    USER'S STOCKS:
    {stocks}

    Return ONLY valid JSON:
    {{
        "ticker": "ticker"
    }}

    If the question does not refer to a specific stock, return:
    {{
        "ticker": null
    }}
    Do not invent a ticker.
    Only select a ticker from the provided stocks.
    """

    response = llm.invoke(prompt).content.strip()
    return json.loads(response)["ticker"]

async def qna(user_id,query):

    context=retrieve_context(user_id,query)
    ticker=identify_ticker(query,context["stocks"])

    if needs_research(query,context) and ticker:

        result=await research_agent.ainvoke({"ticker":ticker})
        research_output=result["final_report"]

        verification_result = await verifier_agent.ainvoke({
            "ticker": ticker,
            "research_output": research_output,
            "iterations": 0
        })

        context["research"] = research_output
        context["verification"] = verification_result["verified_findings"]

    prompt=f"""
    You are Fintel, a portfolio intelligence assistant.
    Answer the user's question using the provided portfolio context.

    USER QUESTION:
    {query}
    PORTFOLIO CONTEXT:
    {context}

    Rules:
    - Use the provided context as the primary source of truth.
    - Do not invent portfolio information.
    - If the context does not contain enough information to answer confidently, say so.
    - Be concise and directly answer the question.
    """

    response=llm.invoke(prompt).content.strip()

    return response
