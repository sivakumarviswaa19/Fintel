from langgraph.graph import START, END, StateGraph
from typing import TypedDict

from database.Knowledge_Graph.retriever import (
    retrieve_company_sector,
    retrieve_company,
    process_subgraph_paths,
    multiple_hop_relationship
)

from database.Knowledge_Graph.graph_service import (
    retrieve_company_relationships,
    retrieve_company_context
)

from fintel.Relationship_Discovery_agent.helper import validate_graph


class State(TypedDict):
    ticker: str
    exchange: str
    company_id: str

    company: dict
    sector: dict | None
    relationships: list[dict]
    historical_events: list[dict]

    expanded_graph: dict
    graph_validation: dict
    graph_context: dict


def company_retrieval_node(State):
    company_id = State["company_id"]

    return {
        "company": retrieve_company(company_id)
    }


def sector_retrieval_node(State):
    company_id = State["company_id"]

    return {
        "sector": retrieve_company_sector(company_id)
    }


def company_relationship_node(State):
    company_id = State["company_id"]

    return {
        "relationships": retrieve_company_relationships(company_id)
    }


def historical_events_node(State):
    ticker = State["ticker"]
    exchange = State["exchange"]

    return {
        "historical_events": retrieve_company_context(ticker, exchange)
    }


def subgraph_expansion_node(State):
    company_id = State["company_id"]

    paths = multiple_hop_relationship(company_id)
    expanded_graph = process_subgraph_paths(paths,primary_company=State["company"])

    return {
        "expanded_graph": expanded_graph
    }


def graph_validation_node(State):
    print("\n========== GRAPH VALIDATION ==========")

    print("Company ID:", State["company_id"])

    print("\nExpanded Graph:")

    from pprint import pprint

    pprint(State["expanded_graph"])
    validate = validate_graph(
        State["expanded_graph"],
        State["company_id"]
    )
    print("\nValidation Result:")

    pprint(validate)

    return {
        "graph_validation": validate
    }


def context_constructor_node(State):

    is_valid = State["graph_validation"]["is_valid"]

    if not is_valid:
        raise ValueError("Invalid graph knowledge")

    graph_context = {
        "company": State["company"],
        "sector": State["sector"],
        "historical_events": State["historical_events"],
        "related_companies": State["expanded_graph"]["companies"],
        "relationships": State["expanded_graph"]["relationships"]
    }

    return {
        "graph_context": graph_context
    }


# Build Graph
graph = StateGraph(State)

graph.add_node("company_retrieval_node", company_retrieval_node)
graph.add_node("sector_retrieval_node", sector_retrieval_node)
graph.add_node("company_relationship_node", company_relationship_node)
graph.add_node("historical_events_node", historical_events_node)
graph.add_node("subgraph_expansion_node", subgraph_expansion_node)
graph.add_node("graph_validation_node", graph_validation_node)
graph.add_node("context_constructor_node", context_constructor_node)

# Edges
graph.add_edge(START, "company_retrieval_node")
graph.add_edge("company_retrieval_node", "sector_retrieval_node")
graph.add_edge("sector_retrieval_node", "company_relationship_node")
graph.add_edge("company_relationship_node", "historical_events_node")
graph.add_edge("historical_events_node", "subgraph_expansion_node")
graph.add_edge("subgraph_expansion_node", "graph_validation_node")
graph.add_edge("graph_validation_node", "context_constructor_node")
graph.add_edge("context_constructor_node", END)


graph_retrieval = graph.compile()