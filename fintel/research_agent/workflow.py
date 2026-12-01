from langgraph.graph import START,END,StateGraph
from typing import TypedDict,Annotated,List,Dict
from langgraph.types import Send

import asyncio
from dotenv import load_dotenv
load_dotenv()

from fintel.research_agent.agents import get_price,get_news_articles,get_price_history_info,search_company_announcements,get_analyst_info,research_gatherer,search_external_mentions

def extra_context_reducer(existing, new):
    if new is None:
        return []
    return (existing or []) + new

class State(TypedDict):
    ticker:str

    memory:str
    stock_info:dict
    news:list
    price_hist:list
    material_news:list[dict]
    material_filings:list[dict]
    deterministic_signals:dict
    company_news:dict

    analyst_action:str
    graph_context:list[dict]

    final_report:dict

# -- nodes for graph --

async def stock_info_node(State):
    return {"stock_info": await get_price(State["ticker"])}


async def news_node(State):
    return {"news":await get_news_articles(State["ticker"])}


async def price_history_node(State):
    return {"price_hist": await get_price_history_info(State["ticker"])}


async def analyst_info_node(State):
    return {"analyst_action": await get_analyst_info(State["ticker"])}

async def company_node(State):
    result = await search_company_announcements(State["ticker"])
    return {"company_news": result}


def fan_out_node(State):
    ticker=State["ticker"]

    return [
        Send("stock",{"ticker":ticker}),
        Send("news",{"ticker":ticker}),
        Send("price_hist",{"ticker":ticker}),
        Send("analyst",{"ticker":ticker}),
        Send("company_news",{"ticker":ticker}),
    ]

def merge_node(State):
    return State

def research_node(State):
    ticker=State["ticker"]
    price_info=State["stock_info"]
    analyst=State["analyst_action"]
    company_news=State["company_news"]
    price_hist=State["price_hist"]
    news=State["news"]
    material_news = State.get("material_news", [])
    material_filings = State.get("material_filings", [])
    graph_context=State.get("graph_context", [])

    deterministic_signals = State.get("deterministic_signals", {})

    final_report = research_gatherer(ticker,price_info,analyst,company_news,price_hist,news,material_news,material_filings,deterministic_signals,graph_context)
    return {"final_report": final_report}

graph=StateGraph(State)

graph.add_node("stock",stock_info_node)
graph.add_node("news",news_node)
graph.add_node("price_hist",price_history_node)
graph.add_node("analyst",analyst_info_node)
graph.add_node("company_news",company_node)
graph.add_node("merge",merge_node)
graph.add_node("research",research_node)



graph.add_conditional_edges(
    START,
    fan_out_node,
    path_map=[
        "stock",
        "news",
        "price_hist",
        "analyst",
        "company_news",
    ]
)

graph.add_edge("stock", "merge")
graph.add_edge("news", "merge")
graph.add_edge("price_hist", "merge")
graph.add_edge("analyst", "merge")
graph.add_edge("company_news", "merge")

graph.add_edge("merge","research")

graph.add_edge("research",END)

research_agent=graph.compile()

#test
"""ticker="AAPL"
response=asyncio.run(research_agent.ainvoke({"ticker":ticker}))
print(response["final_report"])"""














