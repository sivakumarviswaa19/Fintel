from langgraph.graph import StateGraph,END,START
from typing import TypedDict

import asyncio

from fintel.research_agent.workflow import research_agent
from fintel.verification_agent.workflow import verifier_agent
from fintel.notification_engine.scheduler import telegram_message_formatter,should_notify,notification_context_summariser,output_combiner
from fintel.monitoring.monitor import process_ticker

class State(TypedDict):
    user_id:str
    ticker:str
    research_needed:bool

    research_output:dict
    verification_output:dict
    combined_output:dict
    summarised_output:dict
    should_notify:bool

    deterministic_signals:dict
    telegram_message_final:str
    notification_decider_output:dict

# -- Nodes --

async def ticker_processing(State):
    ticker=State["ticker"]

    research,signal=await process_ticker(ticker)
    return {
        "research_needed":research,
        "deterministic_signals":signal
    }

def route_after_ticker_processing(State):

    research=State["research_needed"]
    if research:
        return "research_agent"
    else:
        return END

async def research_agent_node(State):

    r_output=await research_agent.ainvoke(State)
    return {
        "research_output":r_output["final_report"]
    }

async def verification_agent_node(State):
    verification_state = {
        "ticker": State["ticker"],
        "research_output": State["research_output"],
        "iterations": 0
    }

    v_output=await verifier_agent.ainvoke(verification_state)
    return {
        "verification_output": {
            "verified_findings": v_output["verified_findings"],
            "verification_status": "satisfactory" if v_output["critic"] else "not_satisfactory"
        }
    }

def output_combiner_node(State):

    r_output=State["research_output"]
    v_output=State["verification_output"]

    signals=State["deterministic_signals"]
    ticker=State["ticker"]

    output=output_combiner(ticker,r_output,v_output,signals)
    return {
        "combined_output":output
    }

def summariser_node(State):

    return {
        "summarised_output":notification_context_summariser(State["user_id"],State["combined_output"])
    }

def notification_qualifier(State):

    notify=should_notify(State["summarised_output"])
    return {
        "should_notify":notify["should_notify"],
        "notification_decider_output":notify

    }

def route_after_notification_qualifier(State):
    notify=State["should_notify"]
    if notify:
        return "final_drafter"
    else:
        return END

def final_drafter(State):
    msg=telegram_message_formatter(State["summarised_output"],State["notification_decider_output"])
    return {"telegram_message_final":msg}

graph=StateGraph(State)

graph.add_node("ticker_processing", ticker_processing)
graph.add_node("research_agent", research_agent_node)
graph.add_node("verification_agent", verification_agent_node)
graph.add_node("output_combiner", output_combiner_node)
graph.add_node("summariser", summariser_node)
graph.add_node("notification_qualifier", notification_qualifier)

graph.add_node("final_drafter", final_drafter)

graph.add_edge(START, "ticker_processing")

graph.add_conditional_edges(
    "ticker_processing",
    route_after_ticker_processing,
    {
        "research_agent": "research_agent",
        END: END
    }
)

graph.add_edge("research_agent","verification_agent")
graph.add_edge("verification_agent","output_combiner")

graph.add_edge("output_combiner","summariser")
graph.add_edge("summariser","notification_qualifier")

graph.add_conditional_edges("notification_qualifier",route_after_notification_qualifier,
    {
        "final_drafter": "final_drafter",
        END: END
    }
)
graph.add_edge( "final_drafter",END)

fintel=graph.compile()

#test
"""response=asyncio.run(fintel.ainvoke({"ticker":"AAPL"}))
print(response)"""