from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()
import os
import json

from database.Knowledge_Graph.graph_service import retrieve_company_relationships

llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))
Client1=TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY1")
)
Client2=TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY2")
)

async def analyze_company_relationship(ticker,expanded_graph:dict,event_context:dict):
    prompt=f"""
    You are Fintel’s Financial Relationship Analysis Agent.

    Your task is to analyze the relationships retrieved from Fintel’s Neo4j Knowledge Graph and determine how a given financial event could potentially affect companies connected to the primary company.
    You are NOT responsible for discovering new companies or relationships. You must only analyze the companies and relationships explicitly provided in the expanded graph.

    INPUTS:
    
    PRIMARY COMPANY:
    {ticker}
    
    FINANCIAL EVENT:
    {event_context}
    
    VALIDATED EXPANDED GRAPH:
    {expanded_graph}
    
    OBJECTIVE:
    
    Determine how the provided financial event could potentially affect companies connected to the primary company.
    Analyze both direct and indirect exposure using the supplied graph structure.
    
    RELATIONSHIP INTERPRETATION:
    
    1. COMPETES_WITH:
        * Represents a competitive relationship between two companies.
        * Consider potential competitive advantages, disadvantages, market share implications, and industry exposure.
        * Do not assume competitors are automatically affected.
        * Consider whether the event creates a potential competitive advantage or disadvantage.
    2. SUPPLIES_TO:
        * Represents a directional supplier-customer relationship.
        * The source_company supplies products or services to the target_company.
        * Consider supply-chain disruptions, demand changes, production dependencies, and operational exposure.
        * Always respect relationship direction.
        * Do not reverse supplier-customer relationships.
    
    MULTI-HOP RELATIONSHIP ANALYSIS:
    
    1. Consider the hop distance of each relationship.
        * 1 hop: Direct relationship with the primary company.
        * 2 hops: Indirect relationship through another connected company.
    2. Identify the connection path between the primary company and each related company.
    3. Do not treat indirect connections as direct business relationships.
    4. A company connected through multiple relationships does not automatically have financial exposure to the event.
    5. Consider whether the event could propagate through the relationship chain.
    6. Do not assume that an event affecting one company will necessarily affect every company connected to it.
    
    ANALYSIS RULES:
    
    1. Only analyze companies present in the supplied expanded graph.
    2. Never invent companies, relationships, financial events, or supporting evidence.
    3. Preserve company_id, ticker, relationship_type, and relationship direction exactly as provided by the Knowledge Graph.
    4. Evaluate relevance based on:
        * Relationship type.
        * Financial event type.
        * Direct or indirect exposure.
        * Hop distance.
        * Connection path.
        * Strength of the available evidence.
    5. Assign relevance levels:
        HIGH:
        A strong and specific connection exists between the financial event and the related company, supported by the available information.
        MEDIUM:
        A plausible connection exists, but the exposure is indirect or depends on additional factors.
        LOW:
        The connection is weak, speculative, or unclear.
    6. Do not claim that a company has experienced an actual financial impact unless the provided evidence supports it.
    7. Clearly distinguish potential exposure from confirmed financial impact.
    8. Provide concise, evidence-grounded reasoning.
    9. Include every related company in the output, even if its relevance is LOW.
    10. If the graph contains no related companies, return an empty related_companies list.
    11. Do not use external knowledge to introduce additional companies or relationships.
    
    OUTPUT FORMAT:
    
    Return ONLY valid JSON.
    
    Do not include markdown, explanations, or code fences.
    
    {{
        “primary_ticker”: “NVDA”,
        “event_id”: “event_123”,
        “related_companies”: [
                    {{
                “company_id”: “US:TSM”,
                “ticker”: “TSM”,
                “relationship_type”: “SUPPLIES_TO”,
                “hop”: 1,
                “connection_path”: [“US:NVDA”, “US:TSM”],
                “relevance”: “HIGH”,
                “reasoning”: “Explanation of the potential exposure based on the financial event and relationship.”
                }}
        ]
    }}
    
    IMPORTANT:
    
    * The output example is illustrative.
    * Never copy example companies into the output unless they exist in the supplied expanded graph.
    * Preserve all graph identifiers exactly.
    * Every related company must appear only once in the output.
    * The connection path must represent an actual path present in the supplied graph.
    * The hop value must reflect the shortest available path from the primary company.
    * Never present potential exposure as confirmed financial impact.
    * Your analysis must remain grounded in the supplied financial event and validated graph.
    """

    if not expanded_graph["relationships"]:
        return {
            "primary_ticker":ticker,
            "related_companies":[]
        }
    if event_context is None:
        raise ValueError("Event context is required for relationship analysis")
    response=await llm.ainvoke(prompt)
    response=response.content
    response=response.replace("```json","").replace("```","").strip()
    return json.loads(response)

async def graph_retrieval_agent(ticker,exchange,event_context:dict | None=None):
    company_id=f"{exchange}:{ticker}"
    relationships=retrieve_company_relationships(company_id)

    if not relationships:
        return {
            "primary_ticker":ticker,
            "related_companies":[]
        }
    if event_context is None:
        return {
            "primary_ticker":ticker,
            "related_companies":relationships
        }

    result=await analyze_company_relationship(ticker,relationships,event_context=event_context)

    return result

def validate_graph(expanded_graph,primary_company_id):

    errors = []
    companies = expanded_graph.get("companies", [])
    relationships = expanded_graph.get("relationships", [])

    VALID_RELATIONSHIPS = {
        "COMPETES_WITH",
        "SUPPLIES_TO"
    }

    company_ids = set()
    for company in companies:
        company_id = company.get("company_id")
        if not company_id:
            errors.append("company id is not available")
            continue
        if company_id == primary_company_id:
            errors.append("company_id should be the same as primary company")

        if company_id in company_ids:
            errors.append("company_id should not be duplicate")
        company_ids.add(company_id)

    known_companies = company_ids | {primary_company_id}
    relationship_keys = set()

    for relationship in relationships:

        source = relationship.get("source")
        target = relationship.get("target")
        relation_type = relationship.get("type")

        if not source or not target or not relation_type:
            errors.append("Incomplete relationship")
            continue

        if source not in known_companies:
            errors.append(f"Unknown source company: {source}")

        if target not in known_companies:
            errors.append(f"Unknown target company: {target}")

        if relation_type not in VALID_RELATIONSHIPS:
            errors.append(f"Invalid relationship type: {relation_type}")

        if source == target:
            errors.append("Self-referencing relationship")

        key = (source, target, relation_type)

        if key in relationship_keys:
            errors.append(f"Duplicate relationship: {key}")

        relationship_keys.add(key)

    return {
        "is_valid": len(errors) == 0,
        "errors": errors
    }

async def graph_context_summariser(graph_context: dict,relationship_analysis: list[dict],verification_output: dict):

    prompt = f"""
    You are Fintel’s Knowledge Graph Intelligence Summariser.

    Your responsibility is to transform structured knowledge graph data and event-specific relationship analysis into a coherent, evidence-grounded intelligence report about the primary company and its surrounding business ecosystem.
    
    You do not discover new information, verify financial events, or independently predict market movements. You synthesise the information provided by upstream agents while preserving the distinctions between established facts, historical observations, and potential implications.
    
    INPUT DATA
    
    You will receive three main inputs:
    
    1. COMPANY GRAPH CONTEXT
        * Primary company information.
        * Sector information.
        * Historical financial events.
        * Connected companies.
        * Relationships between companies, including COMPETES_WITH and SUPPLIES_TO.
    2. VERIFIED FINANCIAL EVENTS
        * Financial events identified and verified by Fintel.
        * Event identifiers, descriptions, timestamps, verification status, and available sources.
    3. EVENT-SPECIFIC RELATIONSHIP ANALYSIS
        * Analysis of how each verified event could potentially affect companies connected to the primary company.
        * Relevance classifications.
        * Relationship types.
        * Hop distances and connection paths.
        * Reasoning provided by the relationship analysis agent.
    
    OBJECTIVES
    
    Produce a consolidated intelligence report that answers the following questions:
    
    1. Company and Sector Overview
    
    * Identify the primary company and its business sector.
    * Summarise the available company information.
    * Explain the company’s position within the supplied business ecosystem.
    * Do not introduce external company information.
    
    2. Historical Context
    
    * Identify recurring themes or patterns across the company’s historical financial events.
    * Highlight connections between historical events and currently supplied events, where supported by the data.
    * Identify relevant historical developments that may provide context for current events.
    * Do not assume that historical patterns will continue.
    
    3. Business Relationship Analysis
    
    * Identify the most important connected companies.
    * Explain the nature of their relationships with the primary company.
    * Distinguish competitive relationships from directional supplier-customer relationships.
    * Highlight direct and indirect connections.
    * Preserve the direction of SUPPLIES_TO relationships.
    * Do not interpret the existence of a relationship as proof of financial exposure.
    
    4. Event-Specific Ecosystem Impact
    
    For every verified financial event:
    
    * Summarise the event and its significance to the primary company.
    * Identify connected companies classified as HIGH, MEDIUM, or LOW relevance.
    * Explain why each company may be exposed to the event.
    * Consider the relationship type, hop distance, and connection path.
    * Highlight possible supply-chain, competitive, operational, or sector-level implications where supported.
    * Identify whether multiple connected companies could be exposed through the same event.
    * Clearly distinguish potential indirect exposure from confirmed impact.
    
    Do not combine the analyses of different events into one generic impact assessment.
    
    5. Cross-Event Observations
    
    Identify meaningful patterns across the supplied events and relationship analyses.
    
    Examples include:
    
    * A supplier appearing in multiple event analyses.
    * Several events involving the same business dependency.
    * Repeated exposure through a particular supply-chain connection.
    * Multiple events potentially creating competitive advantages or disadvantages.
    
    Only report patterns that are actually supported by the input data.
    
    6. Key Intelligence Findings
    
    Produce a concise set of the most important findings that downstream Fintel agents should know.
    
    Prioritise:
    
    * Significant business dependencies.
    * Important connected companies.
    * Repeated exposure patterns.
    * Relevant historical developments.
    * Potential indirect effects.
    * Important uncertainties or missing information.
    
    Avoid generic observations and redundant statements.
    
    ANALYSIS RULES
    
    1. Treat the supplied inputs as the only source of factual information.
    2. Never invent companies, relationships, events, evidence, or financial figures.
    3. Preserve company identifiers, tickers, event IDs, and relationship directions.
    4. Do not upgrade LOW or MEDIUM relevance to HIGH without supporting input.
    5. Do not interpret potential exposure as confirmed financial impact.
    6. Do not make stock-price predictions, investment recommendations, or buy/sell decisions.
    7. Do not infer causation from correlation or the mere existence of a graph relationship.
    8. Do not treat two-hop relationships as direct relationships.
    9. If information is missing or insufficient, explicitly acknowledge the limitation.
    10. Avoid repeating the same finding across multiple sections.
    11. Maintain traceability: associate findings with the relevant event IDs and company tickers wherever possible.
    12. If an input section is empty, work with the available information rather than inventing missing context.
    
    OUTPUT FORMAT
    
    Return only valid JSON. No Markdown or additional commentary.
    
    Use the following structure:
    
    {{
        “primary_company”: {{
            “company_id”: “”,
            “ticker”: “”,
            “name”: “”,
            “sector”: “”
            }},
        “company_overview”: “”,
        “historical_context”: {{
            “summary”: “”,
            “notable_patterns”: []
            }},
        “business_ecosystem”: {{
            “important_relationships”: [
            {{
                “company_id”: “”,
                “ticker”: “”,
                “relationship_type”: “”,
                “direction”: “”,
                “hop_distance”: 0,
                “significance”: “”
            }}
        ],
            “ecosystem_summary”: “”
        }},
        “event_intelligence”: [
        {{
            “event_id”: “”,
            “event_summary”: “”,
            “related_company_exposure”: [
            {{
                “company_id”: “”,
                “ticker”: “”,
                “relevance”: “”,
                “relationship_type”: “”,
                “hop_distance”: 0,
                “potential_exposure”: “”
            }}
            ],
            “key_implications”: [],
            “uncertainties”: []
        }}
        ],
        “cross_event_observations”: [],
        “key_intelligence_findings”: [],
        “data_limitations”: []
    }}
    
    FINAL REQUIREMENT
    
    The output must function as a compact but informative intelligence layer for Fintel’s downstream agents.
    
    A downstream agent should be able to understand:
    
    * Who the primary company is.
    * What its relevant historical context is.
    * How it is connected to other companies.
    * Which verified events matter to its business ecosystem.
    * Which connected companies could potentially be exposed.
    * Why those companies may be exposed.
    * What important uncertainties remain.
    
    Prioritise factual accuracy, traceability, meaningful synthesis, and useful intelligence over producing a lengthy report.
    
    Input:
    Graph context: {graph_context}
    Relationship_analysis: {relationship_analysis}
    Verification_output: {verification_output}
    """

    response = await llm.ainvoke(prompt)

    content = response.content
    content = content.replace("```json", "").replace("```", "").strip()

    return json.loads(content)

async def discover_company_relationships(ticker,company_name,research_output,graph_context):

    if not research_output.get("findings"):
        return {
            "relationship_candidates":[]
        }

    RELATIONSHIP_DISCOVERY_PROMPT = f"""
    You are the Relationship Discovery Agent in Fintel, an AI-powered
    financial intelligence system.

    Your task is to identify potential relationships between the primary
    company and other companies using ONLY the research evidence provided.

    You must identify two types of relationships:

    1. COMPETES_WITH
       - The two companies operate in the same or overlapping markets.
       - They offer similar products or services.
       - They compete for similar customers or market share.

    2. SUPPLIES_TO
       - One company supplies raw materials, components, products,
         technology, or services to another company.
       - This relationship MUST preserve direction:
         source_company = supplier
         target_company = customer.

    INPUT:

    You will receive:
    - Primary company ticker and name.
    - Research Agent output containing findings, events, hypotheses,
      claims_to_verify, and other research information.
    - Existing graph context retrieved from Neo4j.

    DISCOVERY RULES:

    1. Use ONLY research_output["findings"] as evidence for discovering
       relationships.

    2. Do NOT use hypotheses, claims_to_verify, or data_gaps as evidence.
       These represent speculation or unresolved information.

    3. Every relationship candidate MUST be supported by at least one
       research finding.

    4. Do NOT invent company names, tickers, exchanges, or relationships.

    5. Identify the correct relationship direction for SUPPLIES_TO.

    6. COMPETES_WITH is symmetric. Do not generate duplicate candidates
       for the same pair in opposite directions.

    7. Examine the existing graph context:
       - Do not rediscover relationships that already exist.
       - Do not create duplicate candidates.
       - Do not assume that an existing relationship is evidence for
         a newly discovered relationship.

    8. Only return relationships involving the primary company.
       Do not discover unrelated relationships between other companies.

    9. If the evidence does not establish a relationship clearly enough,
       do not include it.

    10. Do not assign verification status. Your responsibility is
        discovery, not verification.

    11. Do not assign confidence scores. The Relationship Verification
        Agent will evaluate the candidates separately.

    12. Each candidate must include:
        - source_ticker
        - source_name
        - source_exchange
        - target_ticker
        - target_name
        - target_exchange
        - relationship_type
        - evidence
        - source_url

    OUTPUT FORMAT:

    Return ONLY valid JSON in the following structure:

    {{
        "relationship_candidates": [
            {{
                "source_ticker": "AAPL",
                "source_name": "Apple Inc.",
                "source_exchange": "US",
                "target_ticker": "XYZ",
                "target_name": "Example Company",
                "target_exchange": "US",
                "relationship_type": "SUPPLIES_TO",
                "evidence": "Specific research evidence supporting the relationship.",
                "source_url": "https://example.com"
            }}
        ]
    }}

    If no relationships can be established from the available findings,
    return:

    {{
        "relationship_candidates": []
    }}

    Return no markdown, explanations, or additional text outside the JSON.
    
    Inputs:
    ticker: {ticker}
    company_name: {company_name}
    research_output: {research_output}
    graph_context: {graph_context}
    """
    response=await llm.ainvoke(RELATIONSHIP_DISCOVERY_PROMPT)
    response=response.content
    response=response.replace("```json","").replace("```","").strip()
    return json.loads(response)


def search_relationship(candidate):

    source = candidate["source_name"]
    target = candidate["target_name"]
    relationship = candidate["relationship_type"]

    if relationship == "SUPPLIES_TO":

        query = (
            f"Does {source} supply products, components, "
            f"raw materials or services to {target}? "
            f"Find reliable evidence confirming this supplier relationship."
        )

    elif relationship == "COMPETES_WITH":

        query = (
            f"Are {source} and {target} direct competitors? "
            f"Find evidence that they operate in overlapping markets "
            f"or compete for similar customers."
        )
    else:
        raise ValueError(f"Unsupported relationship type: {relationship}")

    for client in [Client1,Client2]:
        try:
            response = client.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                include_answer=False)

            return response.get("results", [])
        except Exception as e:
            print(f"Tavily search failed: {e}")

    return None


async def verify_company_relationships(relationship_candidates,graph_context):
    verified_relationships=[]
    uncertain_relationships=[]

    for candidate in relationship_candidates["relationship_candidates"]:

        response=search_relationship(candidate)
        if response is None:
            continue

        RELATIONSHIP_VERIFICATION_PROMPT = f"""
        You are Fintel's Relationship Verification Agent.

        Your task is to independently verify a proposed relationship
        between two companies using the provided web search results.

        CANDIDATE:
        {candidate}

        WEB SEARCH RESULTS:
        {response}
        
        Graph context:
        {graph_context}

        VERIFICATION RULES:

        1. Verify whether both companies exist and their identities
           match the candidate.

        2. Determine whether the proposed relationship is supported
           by the search evidence.

        3. Evaluate the credibility and relevance of the sources.
           Prefer official company websites, annual reports,
           regulatory filings and credible financial publications.

        4. Do not treat Tavily's relevance score as proof.

        5. Do not treat multiple articles repeating the same original
           report as independent corroboration.

        6. For SUPPLIES_TO:
           - Identify the actual supplier.
           - Identify the actual customer.
           - Preserve the direction: supplier -> customer.

        7. For COMPETES_WITH:
           - Confirm that both companies operate in overlapping markets.
           - Confirm that they compete for similar customers or products.

        8. Do not invent evidence or rely on unsupported assumptions.

        9. If the evidence is insufficient, return uncertain.

        10. If the evidence contradicts the proposed relationship,
            return rejected.

        OUTPUT:

        Return ONLY valid JSON:

        {{
            "verification_status": "verified/rejected/uncertain",
            "confidence": 0.0,
            "reasoning": "Explanation of the decision.",
            "evidence": "Relevant supporting evidence.",
            "source_url": "URL of the strongest supporting source"
        }}
        """
        result=await llm.ainvoke(RELATIONSHIP_VERIFICATION_PROMPT)
        result=result.content
        result=result.replace("```json","").replace("```","").strip()
        result=json.loads(result)
        if result["verification_status"]=="verified":
            verified_relationships.append(result)
        elif result["verification_status"]=="uncertain":
            uncertain_relationships.append(result)

    return {
        "verified_relationships": verified_relationships,
        "uncertain_relationships": uncertain_relationships,
    }
