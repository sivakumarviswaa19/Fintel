from langgraph.graph import START, END, StateGraph
from typing import TypedDict

from fintel.Relationship_Discovery_agent.helper import analyze_company_relationship,graph_context_summariser


class State(TypedDict):
    ticker: str
    expanded_graph: dict
    graph_context: dict
    verified_events:list[dict]

    relationship_analysis: list
    final_outcome: dict



async def analyze_company_relationship_node(State):

    ticker = State["ticker"]
    expanded_graph = State["expanded_graph"]
    verified_events = State["verified_events"]

    relationship_analysis = []


    for event in verified_events:

        result = await analyze_company_relationship(ticker,expanded_graph,event)

        relationship_analysis.append(result)

    return {
        "relationship_analysis": relationship_analysis
    }


async def graph_summariser_node(State):

    graph_context = State["graph_context"]
    relationship_analysis = State["relationship_analysis"]
    verified_events=State["verified_events"]

    final_outcome = await graph_context_summariser(
        graph_context,
        relationship_analysis,
        {"verified_events":verified_events}
    )

    return {
        "final_outcome": final_outcome
    }



graph = StateGraph(State)

graph.add_node("analyze_company_relationship_node",analyze_company_relationship_node)
graph.add_node("graph_summariser_node",graph_summariser_node)


graph.add_edge(START, "analyze_company_relationship_node")
graph.add_edge("analyze_company_relationship_node","graph_summariser_node")
graph.add_edge("graph_summariser_node", END)


graph_analysis = graph.compile()