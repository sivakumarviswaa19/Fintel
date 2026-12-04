from langgraph.graph import StateGraph,START,END
from langgraph.types import Send,Command
from typing import List,Annotated,TypedDict

import asyncio

from fintel.verification_agent.agents import verify_claim,extract_relevant_evidence,targeted_research,assess_findings_agent,extract_verification_tasks,verification_critic_agent



def extra_context_reducer(existing, new):
    if new is None:
        return []
    return (existing or []) + new

class State(TypedDict):
    ticker:str
    research_output:dict
    claims_to_be_verified:list
    verified_findings_1:list
    verified_findings_2:list
    verified_findings:list


    targeted_research_output:list
    relevant_evidence:list
    iterations:int
    critic:bool

# -- Nodes --

def extract_tasks_node(State):
    if State["iterations"]>0:
        return {}

    claims=extract_verification_tasks(State["research_output"])
    return {"claims_to_be_verified":claims}

async def assess_findings_node(State):

    claims=await asyncio.to_thread(assess_findings_agent,State["research_output"])
    return {"verified_findings_1":claims}

async def targeted_research_node(State):

    output=await targeted_research(State["ticker"],State["claims_to_be_verified"])
    return {"targeted_research_output":output}

async def extract_findings_node(State):
    output=await asyncio.to_thread(extract_relevant_evidence,State["ticker"],State["targeted_research_output"])
    return {"verified_findings_2":output}

def fan_out_node(State):

    return [
        Send("assess_finding",State),
        Send("targeted_research",State)
    ]

def merge_node(State):
    return {
        "verified_findings":State["verified_findings_1"]+State["verified_findings_2"]
    }

async def critic_node(State):
    output=await asyncio.to_thread(verification_critic_agent,State["verified_findings"])
    return {"critic":output["satisfactory"],"claims_to_be_verified":output.get("claims_needing_research")}

def route_after_critic_node(State):
    flag=State["critic"]

    if flag:
        return END
    if State["iterations"]>=1:
        return END

    return "reset"

def reset_node(State):
    return {
        "targeted_research_output": [],
        "verified_findings_1": [],
        "verified_findings_2": [],
        "verified_findings": [],
        "iterations": State["iterations"] + 1
    }




graph=StateGraph(State)

graph.add_node("extract_task",extract_tasks_node)
graph.add_node("assess_finding",assess_findings_node)
graph.add_node("targeted_research",targeted_research_node)
graph.add_node("extract_finding",extract_findings_node)
graph.add_node("merge_node",merge_node)
graph.add_node("critic_node",critic_node)
graph.add_node("reset",reset_node)

graph.add_edge(START,"extract_task")

graph.add_conditional_edges("extract_task",fan_out_node,
                            {
                                "targeted_research":"targeted_research",
                                "assess_finding":"assess_finding"
                            })

graph.add_edge("targeted_research","extract_finding")
graph.add_edge(
    ["extract_finding", "assess_finding"],
    "merge_node"
)

graph.add_edge("merge_node","critic_node")
graph.add_conditional_edges("critic_node",route_after_critic_node,
                            {
                                "reset":"reset",
                                END:END
                            })
graph.add_edge("reset","extract_task")


verifier_agent=graph.compile()

#test
"""output=asyncio.run(verifier_agent.ainvoke({"ticker":"AAPL","research_output":{'ticker': 'AAPL', 'summary': 'AAPL closed at $330.32 on October 1, down 0.81% from the prior close of $333.02, after trading between $325.81 and $332.48. The supplied history shows the stock rose from a $324.96 close on September 2 to $341.07 on September 25, then declined to $330.32 by October 1. No news articles or formal analyst-rating data were supplied, so the reason for the recent movement is not established.', 'findings': [{'claim': 'AAPL closed at $330.32 on October 1, 2026, down 0.81% from the previous close.', 'evidence': 'The price snapshot reports currentPrice 330.32, regularMarketPreviousClose 333.02, and regularMarketChangePercent -0.810757; the October 1 history entry reports a close of 330.3200073242.', 'type': 'price', 'source': 'Supplied price snapshot and recent price history', 'url': None, 'status': 'data', 'confidence': 'high'}, {'claim': "AAPL's October 1 intraday range was $325.81 to $332.48.", 'evidence': 'The price snapshot reports regularMarketDayLow 325.81 and regularMarketDayHigh 332.4816; the October 1 history entry reports a low of 325.8099975586 and high of 332.4800109863.', 'type': 'price', 'source': 'Supplied price snapshot and recent price history', 'url': None, 'status': 'data', 'confidence': 'high'}, {'claim': 'AAPL rose from a $324.96 close on September 2 to a $341.07 close on September 25, before closing at $330.32 on October 1.', 'evidence': 'The supplied history reports closes of 324.9599914551 on September 2, 341.0700073242 on September 25, and 330.3200073242 on October 1.', 'type': 'price', 'source': 'Supplied recent price history', 'url': None, 'status': 'data', 'confidence': 'high'}, {'claim': "Apple's supplied security-release page lists iOS 26.0.1 and iPadOS 26.0.1 releases dated September 29, 2025.", 'evidence': 'The Apple Support page content lists “iOS 26.0.1 and iPadOS 26.0.1” for supported devices with the date “29 Sep 2025.”', 'type': 'company', 'source': 'Apple Support: Apple security releases', 'url': 'https://support.apple.com/en-us/100100', 'status': 'official', 'confidence': 'high'}, {'claim': "The current price is below AAPL's supplied 52-week high but above its supplied 52-week low.", 'evidence': 'The price snapshot reports currentPrice 330.32, fiftyTwoWeekHigh 345.34, and fiftyTwoWeekLow 243.42.', 'type': 'price', 'source': 'Supplied price snapshot', 'url': None, 'status': 'data', 'confidence': 'high'}], 'hypotheses': ['The October 1 decline may reflect trading dynamics or an unprovided catalyst, but the supplied evidence does not identify a cause.'], 'analyst_view': None, 'claims_to_verify': ['What specific event or factor, if any, contributed to the October 1 decline?', 'Whether formal analyst ratings, upgrades, downgrades, or price-target changes were issued recently.', 'Whether additional material company announcements or news coincided with the September price movements.'], 'data_gaps': ['No news articles supplied.', 'Formal analyst ratings and price targets unavailable.', 'No causal explanation for recent price moves.']},"iterations":0}))
print(output["verified_findings"])"""