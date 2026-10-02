from langgraph.graph import StateGraph,START,END
from langgraph.types import Send,Command
from typing import List,Annotated,TypedDict

from fintel.verification_agent.agents import verify_claim,extract_relevant_evidence,targeted_research,assess_findings_agent,extract_verification_tasks,verification_critic_agent


def extra_context_reducer(existing, new):
    if new is None:
        return []
    return (existing or []) + new

class State(TypedDict):
    research_output:list

    claims_to_be_verified:list
    verified_findings:Annotated[list,extra_context_reducer]

    targeted_research_output:list
    relevant_evidence:list
    iterations:int
    critic:bool

# -- Nodes --

def extract_tasks_node(State):

    claims=extract_verification_tasks(State["research_output"])

    return {"claims_to_be_verified":claims}

def assess_findings_node(State):

    claims=assess_findings_agent(State["research_output"])
    return {"verified_findings":claims}

def targeted_research_node(State):

    output=targeted_research(State["claims_to_be_verified"])
    return {"targeted_research_output":output}

def extract_findings_node(State):
    output=extract_relevant_evidence(State["targeted_research_output"])
    return {"verified_findings":output}

def fan_out_node(State):

    return [
        Send("assess_finding",State),
        Send("targeted_research",State)
    ]

def merge_node(State):
    return State

def critic_node(State):
    output=verification_critic_agent(State["verified_findings"])
    return {"critic":output["satisfactory"]}

def route_after_critic_node(State):
    flag=State["critic"]

    if flag and State["iterations"]<3:
        return Command(goto=END)
    elif State["iterations"]>=3:
        return Command(goto=END)

    return Command(goto="extract_task",update={"iterations": State["iterations"] + 1})




graph=StateGraph(State)

graph.add_node("extract_task",extract_tasks_node)
graph.add_node("assess_finding",assess_findings_node)
graph.add_node("targeted_research",targeted_research_node)
graph.add_node("extract_finding",extract_findings_node)
graph.add_node("merge_node",merge_node)
graph.add_node("critic_node",critic_node)

graph.add_edge(START,"extract_task")

graph.add_conditional_edges("extract_task",fan_out_node,
                            {
                                "targeted_research":"targeted_research",
                                "assess_finding":"assess_finding"
                            })

graph.add_edge("targeted_research","extract_finding")
graph.add_edge("extract_finding","merge_node")
graph.add_edge("assess_finding","merge_node")

graph.add_edge("merge_node","critic_node")
graph.add_conditional_edges("critic_node",route_after_critic_node,
                            {
                                "extract_task":"extract_task",
                                END:END
                            })


verifier_agent=graph.compile()

