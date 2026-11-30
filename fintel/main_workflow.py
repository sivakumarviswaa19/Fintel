from langgraph.graph import StateGraph,END,START
from typing import TypedDict

import asyncio
from fintel.research_agent.finance_mcp import get_stock_info
from fintel.research_agent.workflow import research_agent
from fintel.verification_agent.workflow import verifier_agent
from fintel.notification_engine.scheduler import telegram_message_formatter,should_notify,notification_context_summariser,output_combiner
from fintel.monitoring.monitor import process_ticker
from fintel.monitoring.event_duplication import generate_event_key
from database.Knowledge_Graph.graph_service import save_to_knowledge_graph,retrieve_company_context
from fintel.Relationship_Discovery_agent.graph_retrieval_workflow import graph_retrieval
from fintel.Relationship_Discovery_agent.relationship_analysis_workflow import graph_analysis
from fintel.Relationship_Discovery_agent.helper import discover_company_relationships,verify_company_relationships

from database.queries import claim_event

class State(TypedDict):
    user_id:str
    ticker:str
    research_needed:bool

    company_name:str
    sector_name:str

    research_output:dict
    verification_output:dict
    combined_output:dict
    summarised_output:dict
    should_notify:bool

    material_news:list[dict]
    material_filings:list[dict]

    deterministic_signals:dict
    telegram_message_final:str
    notification_decider_output:dict

    claimed_events:list[dict]
    duplicate_events:list[dict]

    graph_context:dict
    expanded_graph:dict

    graph_analysis_summary:dict
    relationship_analysis:list
    discovered_relationships:list[dict]
    verified_relationships:list[dict]


# -- Nodes --

async def company_profile_node(state):

    ticker = state["ticker"]

    company_info = await get_stock_info(ticker)

    return {
        "company_name": company_info.get("longName"),
        "sector_name": company_info.get("sector")
    }

async def ticker_processing(State):
    ticker=State["ticker"]
    user_id=State["user_id"]
    research,context=await process_ticker(ticker,user_id)
    print("\n========== MONITOR DEBUG ==========")
    print("Ticker:", ticker)
    print("Research decision:", research)
    print("Context:", context)
    print("Context type:", type(context))
    if context is None:
        return {
            "research_needed": False,
            "deterministic_signals": {},
            "material_news": [],
            "material_filings": []
        }

    return {
        "research_needed": research,
        "deterministic_signals": context["deterministic_signals"],
        "material_news": context["news"],
        "material_filings": context["filings"]
    }

def route_after_ticker_processing(State):

    research=State["research_needed"]
    if research:
        return "graph_reader"
    else:
        return END

async def graph_reader_node(State):
    ticker=State["ticker"]

    if ticker.endswith(".NS"):
        symbol = ticker.removesuffix(".NS")
        exchange="NSE"
    elif ticker.endswith(".BO"):
        symbol = ticker.removesuffix(".BO")
        exchange="BSE"
    else:
        symbol = ticker
        exchange="US"

    company_id=f"{exchange}:{symbol}"
    result = await graph_retrieval.ainvoke({"ticker": symbol,"exchange": exchange,"company_id": company_id})
    return {
        "graph_context":result["graph_context"],
        "expanded_graph":result["expanded_graph"]
    }


async def research_agent_node(State):
    research_state = {
        "ticker": State["ticker"],
        "material_news": State["material_news"],
        "material_filings": State["material_filings"],
        "deterministic_signals": State["deterministic_signals"],
        "graph_context": State.get("graph_context",[]),
    }

    r_output=await research_agent.ainvoke(research_state)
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

async def graph_analysis_node(State):
    ticker=State["ticker"]
    expanded_graph=State["expanded_graph"]
    context=State["graph_context"]

    analysis=await graph_analysis.ainvoke({"ticker":ticker,"expanded_graph":expanded_graph,"graph_context":context,"verification_output":State["verification_output"]})
    return {
        "relationship_analysis":analysis["relationship_analysis"],
        "graph_analysis_summary": analysis["graph_analysis_summary"]
    }

async def relationship_discovery_node(State):

    result = await discover_company_relationships(ticker=State["ticker"],company_name=State["company_name"],
                                                  research_output=State["research_output"],graph_context=State["graph_context"])

    return {
        "discovered_relationships": result["relationship_candidates"]
    }

async def relationship_verifier_node(State):
    relationships={
        "relationship_candidates":State["discovered_relationships"]
    }
    return {
        "verified_relationships":verify_company_relationships(relationships,State["graph_context"])["verified_relationships"]
    }

async def graph_writer_node(State):
    ticker=State["ticker"]
    if ticker.endswith(".NS"):
        exchange = "NSE"
        symbol = ticker.removesuffix(".NS")

    elif ticker.endswith(".BO"):
        exchange = "BSE"
        symbol = ticker.removesuffix(".BO")

    else:
        exchange = "US"
        symbol = ticker
    stored_events=await asyncio.to_thread(save_to_knowledge_graph,symbol,State["company_name"],exchange,State["sector_name"],
                                          State["research_output"],State["verification_output"],State["verified_relationships"])
    return {}


def output_combiner_node(State):

    r_output=State["research_output"]
    v_output=State["verification_output"]

    signals=State["deterministic_signals"]
    ticker=State["ticker"]
    graph_context=State.get("graph_context")

    output=output_combiner(ticker,r_output,v_output,signals,graph_context)
    return {
        "combined_output":output
    }

def summariser_node(State):

    return {
        "summarised_output":notification_context_summariser(State["user_id"],State["combined_output"])
    }

def notification_qualifier(State):
    signals = State.get("deterministic_signals", {})
    triggered_triggers = signals.get("triggered_triggers", [])

    if triggered_triggers:
        return {
            "should_notify":True,
            "notification_decider_output":{
                "ticker":State["ticker"],
                "should_notify":True,
                "reason": "A user-defined price threshold has been reached."
            }
        }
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

def event_duplication_node(State):
    ticker=State["ticker"]
    user_id=State["user_id"]
    research_output=State["research_output"]

    events=research_output.get("events",[])
    findings=research_output.get("findings",[])

    new_events=[]
    duplicate_events=[]

    for event in events:
        key=generate_event_key(event)
        claimed_event=claim_event(user_id,ticker,key,event)

        event_with_key = {**event,"event_key": key}

        if claimed_event:
            new_events.append(event_with_key)
        else:
            duplicate_events.append(event_with_key)

    duplicate_ids={
        event["event_id"] for event in duplicate_events
    }
    filtered_filings=[
        finding for finding in findings if finding.get("event_id") not in duplicate_ids
    ]

    claims_to_verify=research_output.get("claims_to_verify",[])
    filtered_claims=[
        claim for claim in claims_to_verify if claim.get("event_id") not in duplicate_ids
    ]


    filtered_research = {**research_output,"events": new_events,"findings": filtered_filings,"claims_to_verify": filtered_claims}

    return {"claimed_events":new_events,"duplicate_events":duplicate_events,"research_output":filtered_research}

def route_after_event_deduplication(state):

    new_events = state["claimed_events"]
    signals = state.get("deterministic_signals", {})

    price_significant = signals.get(
        "price_significant",
        False
    )

    triggered_triggers = signals.get(
        "triggered_triggers",
        []
    )

    if new_events or price_significant or triggered_triggers:
        return "verification_agent"

    return END

def final_drafter(State):
    msg=telegram_message_formatter(State["summarised_output"],State["notification_decider_output"])
    return {"telegram_message_final":msg}

graph=StateGraph(State)

graph.add_node("company_profile",company_profile_node)
graph.add_node("ticker_processing", ticker_processing)
graph.add_node("research_agent", research_agent_node)
graph.add_node("verification_agent", verification_agent_node)
graph.add_node("output_combiner", output_combiner_node)
graph.add_node("summariser", summariser_node)
graph.add_node("notification_qualifier", notification_qualifier)
graph.add_node("event_deduplication",event_duplication_node)
graph.add_node("graph_writer",graph_writer_node)
graph.add_node("graph_reader",graph_reader_node)
graph.add_node("relationship_discovery",relationship_discovery_node)
graph.add_node("relationship_verifier",relationship_verifier_node)
graph.add_node("graph_analysis",graph_analysis_node)


graph.add_node("final_drafter", final_drafter)

graph.add_edge(START, "company_profile")
graph.add_edge("company_profile", "ticker_processing")

graph.add_conditional_edges(
    "ticker_processing",
    route_after_ticker_processing,
    {
        "graph_reader": "graph_reader",
        END: END
    }
)
graph.add_edge("graph_reader","research_agent")
graph.add_edge("research_agent","event_deduplication")
graph.add_conditional_edges("event_deduplication",route_after_event_deduplication,
    {
        "verification_agent": "verification_agent",
        END: END
    }
)
graph.add_edge("verification_agent","relationship_discovery")
graph.add_edge("relationship_discovery","relationship_verifier")
graph.add_edge("relationship_verifier","graph_analysis")
graph.add_edge("graph_analysis","graph_writer")
graph.add_edge("graph_writer","output_combiner")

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


# ==================== FINTEL TEST ====================

import asyncio
from pprint import pprint

from database.Knowledge_Graph.graph_service import retrieve_company_context


async def run_fintel():

    ticker = "QQQM"
    user_id = "bf374b5a-22d1-444b-b217-fea605d9e1d1"

    print(f"\n{'=' * 20} TESTING {ticker} {'=' * 20}")

    # 1. Check existing Neo4j memory
    print("\n========== GRAPH BEFORE EXECUTION ==========")

    before = await asyncio.to_thread(
        retrieve_company_context,
        ticker,
        10
    )

    print("Existing events:", len(before))
    pprint(before)

    # 2. Execute Fintel
    response = await fintel.ainvoke({
        "ticker": ticker,
        "user_id": user_id
    })

    # 3. Monitoring
    print("\n========== MONITORING ==========")

    print("Research needed:", response.get("research_needed"))

    print("\nMaterial news:")
    pprint(response.get("material_news", []))

    print("\nMaterial filings:")
    pprint(response.get("material_filings", []))

    print("\nDeterministic signals:")
    pprint(response.get("deterministic_signals", {}))

    # 4. Graph Memory
    print("\n========== GRAPH MEMORY ==========")

    graph_context = response.get("graph_context", [])

    print("Historical events retrieved:", len(graph_context))
    pprint(graph_context)

    # 5. Research Agent
    print("\n========== RESEARCH OUTPUT ==========")

    research = response.get("research_output") or {}

    print("\nSummary:")
    print(research.get("summary"))

    print("\nEvents:")
    pprint(research.get("events", []))

    print("\nFindings:")
    pprint(research.get("findings", []))

    print("\nClaims to verify:")
    pprint(research.get("claims_to_verify", []))

    # 6. Event Deduplication
    print("\n========== DUPLICATE DETECTION ==========")

    claimed = response.get("claimed_events", [])
    duplicates = response.get("duplicate_events", [])

    print("New events:", len(claimed))
    pprint(claimed)

    print("\nDuplicate events:", len(duplicates))
    pprint(duplicates)

    # 7. Verification Agent
    print("\n========== VERIFICATION ==========")

    verification = response.get("verification_output") or {}

    print("Verification status:")
    print(verification.get("verification_status"))

    print("\nVerified findings:")
    pprint(verification.get("verified_findings", []))

    # 8. Graph Storage
    print("\n========== GRAPH STORAGE ==========")

    after = await asyncio.to_thread(
        retrieve_company_context,
        ticker,
        10
    )

    print("Events before:", len(before))
    print("Events after:", len(after))
    print("Newly visible events:", len(after) - len(before))

    print("\nStored events:")
    pprint(after)

    # 9. Notification Decision
    print("\n========== NOTIFICATION ==========")

    print("Should notify:", response.get("should_notify"))

    print("\nNotification decision:")
    pprint(response.get("notification_decider_output"))

    # 10. Final Telegram Message
    print("\n========== FINAL MESSAGE ==========")

    print(response.get("telegram_message_final"))

    print(f"\n{'=' * 20} TEST COMPLETE {'=' * 20}")


if __name__ == "__main__":
    asyncio.run(run_fintel())