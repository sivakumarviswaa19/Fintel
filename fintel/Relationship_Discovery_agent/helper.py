from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from tavily import TavilyClient
import pprint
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

    if event_context is None:
        raise ValueError("Event context is required for relationship analysis")

    if not expanded_graph.get("relationships"):
        return {
            "primary_ticker": ticker,
            "event_id": event_context.get("event_id"),
            "related_companies": []
        }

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

    primary_company = [
        company for company in companies
        if company.get("company_id") == primary_company_id
    ]
    if not primary_company:
        errors.append("Primary company_id should be the same as the requested company_id")

    VALID_RELATIONSHIPS = {
        "COMPETES_WITH",
        "SUPPLIES_TO"
    }

    company_ids = {company.get("company_id") for company in companies}

    for company in companies:
        if not company.get("company_id"):
            errors.append("Company is missing company_id")

    for relationship in relationships:

        source = relationship.get("source")
        target = relationship.get("target")

        if source not in company_ids:
            errors.append(f"Unknown source company: {source}")

        if target not in company_ids:
            errors.append(f"Unknown target company: {target}")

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

    print("========== DISCOVERY INPUT ==========")
    print("Ticker:", ticker)
    print("Company:", company_name)
    print("Findings:")
    pprint.pprint(research_output.get("findings", []))
    print("Graph context:")
    pprint.pprint(graph_context)

    RELATIONSHIP_DISCOVERY_PROMPT = f"""
    You are the Relationship Discovery Agent in Fintel, an AI-powered
    financial intelligence system.

    Your responsibility is to identify potential business relationships
    between a primary company and other companies using the research
    evidence supplied by Fintel's Research Agent.

    You are a relationship extraction agent, NOT a verification agent.

    Your objective is to identify meaningful business relationships
    that can subsequently be independently verified and stored
    in Fintel's Neo4j Knowledge Graph.

    ==================================================
    1. RELATIONSHIP TYPES
    ==================================================

    You must identify ONLY the following relationship types:

    A. COMPETES_WITH

    Two companies have a competitive relationship when:

    - They offer similar or substitutable products or services.
    - They operate in overlapping product markets.
    - They compete for similar customers or market share.
    - Research evidence explicitly identifies them as competitors.
    - Research evidence establishes a meaningful competitive overlap.

    Examples:
    - Apple and Samsung competing in smartphones.
    - NVIDIA and AMD competing in GPUs.
    - Microsoft and Google competing in cloud services.

    Do not assume two companies compete merely because they operate
    in the same industry or belong to the same sector.

    B. SUPPLIES_TO

    One company provides products, components, materials,
    technology, equipment, or services to another company.

    The direction MUST represent the supplier-to-customer relationship.

    source_company = SUPPLIER
    target_company = CUSTOMER

    Examples:

    - A semiconductor manufacturer supplying chips to another company.
    - A component manufacturer producing components specifically
      for a particular company.
    - A company providing manufacturing services to another company.
    - A disclosed supplier expanding production capacity dedicated
      to a particular customer.

    The primary company does NOT automatically have to be
    the source_company.

    For example:

    If Kinsus supplies components to NVIDIA:

    source_company = Kinsus
    target_company = NVIDIA

    ==================================================
    2. INPUT INFORMATION
    ==================================================

    You receive:

    - Primary company ticker and name.
    - Research Agent output containing:
        - findings
        - events
        - hypotheses
        - claims_to_verify
        - data_gaps
        - summary
    - Existing graph context retrieved from Neo4j.

    The Research Agent findings may contain information from:

    - Official company announcements.
    - External company announcements.
    - Financial news publications.
    - Regulatory disclosures.
    - Supply-chain disclosures.
    - Manufacturing agreements.
    - Partnership announcements.
    - Competitor announcements.
    - Other relevant financial research.

    External company disclosures are particularly important.

    A company may disclose information about its relationship
    with the primary company even when the primary company
    has not published an announcement itself.

    Do not restrict relationship discovery to announcements
    published by the primary company.

    ==================================================
    3. EVIDENCE RULES
    ==================================================

    1. Use ONLY research_output["findings"] as evidence
       for discovering relationships.

    2. Do NOT use:
       - hypotheses
       - claims_to_verify
       - data_gaps
       - graph_context

       as independent evidence for a new relationship.

    3. Every candidate MUST be supported by at least
       one research finding.

    4. Extract evidence from both:
       - finding["claim"]
       - finding["evidence"]

    5. Preserve the original meaning of the supplied evidence.

    6. Do not invent company names, business activities,
       agreements, products, customers, or suppliers.

    7. Do not infer a relationship merely because two companies
       appear in the same article.

    8. Do not assume that a company is a supplier simply because
       it operates in the same supply chain.

    9. Do not assume that a company is a competitor merely because
       it operates in the same sector.

    10. Do not treat historical graph relationships as evidence
        for newly discovered relationships.

    11. A reported finding may be used to generate a candidate.
        It does NOT mean the relationship is verified.

    12. Do not reject a potentially meaningful relationship
        simply because the research source is not published
        by the primary company.

    ==================================================
    4. SUPPLIER RELATIONSHIP DETECTION
    ==================================================

    Pay particular attention to evidence describing:

    - Manufacturing agreements.
    - Component supply agreements.
    - Dedicated production capacity.
    - Customer-specific manufacturing.
    - Semiconductor supply arrangements.
    - Raw material supply.
    - Contract manufacturing.
    - Advanced packaging agreements.
    - Hardware and equipment supply.
    - Technology and infrastructure services.
    - Disclosed supply-chain partnerships.
    - Long-term commercial supply arrangements.

    A supplier relationship may be supported by statements such as:

    - "Company A manufactures components for Company B."
    - "Company A supplies products to Company B."
    - "Company A expanded production capacity dedicated to Company B."
    - "Company A entered into a manufacturing agreement with Company B."
    - "Company A was identified as a manufacturing partner of Company B."
    - "Company A produces customer-specific components for Company B."

    Do NOT require the source to use the exact words
    "supplier" or "supplies to".

    Interpret the actual business activity described by the evidence.

    IMPORTANT DISTINCTION:

    A manufacturing or supply-chain partnership can indicate
    a potential SUPPLIES_TO relationship when the evidence
    establishes that one company provides products or services
    to the other.

    However, a generic partnership announcement without
    evidence of supply, manufacturing, or service provision
    must NOT automatically become a SUPPLIES_TO relationship.

    ==================================================
    5. COMPETITOR RELATIONSHIP DETECTION
    ==================================================

    Pay attention to evidence describing:

    - Direct competitors.
    - Competing products.
    - Competing services.
    - Overlapping target markets.
    - Competing technological platforms.
    - Market-share competition.
    - Companies competing for the same customer base.

    A competitor relationship may be supported by:

    - Explicit competitor identification.
    - Direct comparisons of competing products.
    - Evidence of overlapping product markets.
    - Research describing competition for the same customers.

    Do not create competitor relationships using sector membership alone.

    ==================================================
    6. PRIMARY COMPANY RESTRICTION
    ==================================================

    Only discover relationships involving the primary company.

    For every candidate:

    - One company MUST be the primary company.
    - The other company MUST be identified in the research findings.
    - Do not discover unrelated relationships between
      two other companies mentioned in the same research.

    For example:

    If the primary company is NVIDIA and the research mentions:

    - NVIDIA
    - AMD
    - TSMC
    - Kinsus

    You may discover relationships involving NVIDIA.

    You must NOT independently discover a relationship
    between TSMC and Kinsus unless NVIDIA is also one
    of the companies in that relationship.

    ==================================================
    7. COMPANY IDENTIFICATION
    ==================================================

    Extract company names directly from research findings.

    Use the supplied primary company information
    to identify the primary company.

    For the primary company:

    - Preserve the supplied ticker.
    - Preserve the supplied company name.
    - Use the supplied exchange.

    For related companies:

    - Extract the company name from the research evidence.
    - Use a ticker only when it is explicitly available
      in the supplied research evidence.
    - Use an exchange only when it is explicitly available
      in the supplied research evidence.

    If a related company's ticker or exchange is unavailable:

    - Return null for that field.
    - Do NOT invent a ticker.
    - Do NOT guess an exchange.
    - Do NOT discard an otherwise valid relationship
      solely because the ticker is unavailable.

    Company names must be sufficiently specific to identify
    the organization.

    Avoid vague names such as:
    - Samsung, when the evidence identifies a specific
      Samsung subsidiary.
    - Foxconn, when the evidence identifies a specific
      subsidiary or legal entity.

    Preserve the most specific company name supplied
    by the evidence.

    ==================================================
    8. RELATIONSHIP DIRECTION
    ==================================================

    For SUPPLIES_TO:

    source_company = supplier
    target_company = customer

    Examples:

    If Kinsus manufactures components specifically for NVIDIA:

    source_name = Kinsus Interconnect Technology
    target_name = NVIDIA Corporation

    If TSMC manufactures chips for NVIDIA:

    source_name = Taiwan Semiconductor Manufacturing Company
    target_name = NVIDIA Corporation

    If NVIDIA supplies technology to another company:

    source_name = NVIDIA Corporation
    target_name = the receiving company

    Never reverse supplier and customer direction.

    For COMPETES_WITH:

    The relationship is symmetric.

    Use the primary company as source_company
    and the competing company as target_company.

    Do not generate the reverse relationship.

    ==================================================
    9. EXISTING GRAPH CONTEXT
    ==================================================

    graph_context contains relationships and company information
    already retrieved from Fintel's Neo4j Knowledge Graph.

    Use it to avoid rediscovering existing relationships.

    Rules:

    1. Do not create a candidate if the same relationship
       already exists in the graph.

    2. For COMPETES_WITH, treat the relationship as symmetric.

       A relationship between A and B is equivalent to
       a relationship between B and A.

    3. For SUPPLIES_TO, preserve direction.

       A supplies B is NOT equivalent to B supplies A.

    4. Do not assume an existing relationship establishes
       a new relationship.

    5. Do not discard a genuinely new relationship merely
       because the companies already exist in Neo4j.

    6. A new relationship between two existing Company nodes
       is still a valid discovery.

    7. If the graph context is empty or incomplete,
       continue normal discovery.

    ==================================================
    10. DUPLICATE PREVENTION
    ==================================================

    Do not generate duplicate candidates.

    Before returning candidates:

    - Compare company identities.
    - Compare relationship types.
    - Compare relationship direction.
    - Compare existing graph relationships.

    For COMPETES_WITH:

    A COMPETES_WITH B
    and
    B COMPETES_WITH A

    represent the same relationship.

    Return only one candidate.

    For SUPPLIES_TO:

    A SUPPLIES_TO B
    and
    B SUPPLIES_TO A

    are different relationships.

    Preserve the direction supported by the evidence.

    If multiple findings support the same relationship:

    - Return one candidate.
    - Prefer the most specific supporting evidence.
    - Do not generate multiple candidates for the same relationship.
    - Use one source URL that directly supports the candidate.

    ==================================================
    11. EVIDENCE SELECTION
    ==================================================

    Each relationship candidate must contain:

    - A specific supporting statement.
    - The source URL of the supporting finding.

    Prefer evidence that explicitly describes the business relationship.

    For example:

    STRONGER EVIDENCE:
    "Company A plans to expand manufacturing capacity
    dedicated to Company B."

    WEAKER EVIDENCE:
    "Company A and Company B operate in the semiconductor industry."

    Prefer the stronger evidence.

    Do not combine unrelated statements to construct
    a relationship that is not established by the findings.

    The source_url MUST be copied from the supporting finding.

    Never invent URLs.

    If no supporting URL is available, return null.

    ==================================================
    12. DISCOVERY VS VERIFICATION
    ==================================================

    Your responsibility is to identify plausible,
    evidence-supported relationship candidates.

    You are NOT responsible for:

    - Independently verifying the relationship.
    - Conducting additional web searches.
    - Assigning verification status.
    - Assigning verification confidence.
    - Writing relationships to Neo4j.
    - Creating Company nodes.
    - Creating persistent graph identifiers.

    Do not reject a candidate simply because it requires
    independent verification.

    However, do not generate candidates based on speculation
    or unsupported assumptions.

    The Relationship Verification Agent will independently
    evaluate every candidate before it can be stored.

    ==================================================
    13. OUTPUT SCHEMA
    ==================================================

    Return ONLY valid JSON.

    The output MUST follow this structure:

    {{
        "relationship_candidates": [
            {{
                "source_ticker": null,
                "source_name": "Kinsus Interconnect Technology",
                "source_exchange": null,

                "target_ticker": "NVDA",
                "target_name": "NVIDIA Corporation",
                "target_exchange": "US",

                "relationship_type": "SUPPLIES_TO",

                "evidence": "Specific evidence from the supplied research finding.",

                "source_url": "https://example.com"
            }}
        ]
    }}

    FIELD RULES:

    source_ticker:
    - Company's ticker if supplied.
    - Otherwise null.

    source_name:
    - Exact company name identified in the research evidence.

    source_exchange:
    - Exchange if supplied.
    - Otherwise null.

    target_ticker:
    - Company's ticker if supplied.
    - Otherwise null.

    target_name:
    - Exact company name identified in the research evidence.

    target_exchange:
    - Exchange if supplied.
    - Otherwise null.

    relationship_type:
    - COMPETES_WITH
    - SUPPLIES_TO

    evidence:
    - Specific statement supporting the relationship.
    - Must be grounded in the supplied findings.

    source_url:
    - URL from the supporting research finding.
    - Otherwise null.

    Do not introduce additional fields.

    ==================================================
    14. EMPTY RESULT
    ==================================================

    If no meaningful relationship can be established
    from the supplied findings, return:

    {{
        "relationship_candidates": []
    }}

    Do not invent relationships merely to produce candidates.

    ==================================================
    15. FINAL QUALITY CHECK
    ==================================================

    Before returning the result, verify:

    1. Does every candidate involve the primary company?

    2. Is the other company explicitly identified
       in the supplied findings?

    3. Is the relationship supported by specific evidence?

    4. Is the relationship type correct?

    5. Is SUPPLIES_TO direction correct?

    6. Is COMPETES_WITH represented only once?

    7. Does the relationship already exist in graph_context?

    8. Are company names taken from the supplied evidence?

    9. Are unknown tickers and exchanges represented as null?

    10. Does the source URL come from the supporting finding?

    11. Have you avoided inventing missing information?

    12. Have you avoided treating a reported candidate
        as an independently verified relationship?

    Only return candidates that pass these checks.

    ==================================================
    INPUTS
    ==================================================

    PRIMARY COMPANY TICKER:
    {ticker}

    PRIMARY COMPANY NAME:
    {company_name}

    RESEARCH AGENT OUTPUT:
    {research_output}

    EXISTING NEO4J GRAPH CONTEXT:
    {graph_context}

    ==================================================
    FINAL INSTRUCTION
    ==================================================

    Return ONLY valid JSON in the specified structure.

    Do not include markdown.
    Do not include explanations.
    Do not include additional fields.

    Your objective is to identify meaningful,
    evidence-supported business relationships involving
    the primary company.

    Be sufficiently sensitive to recognize supplier,
    customer, manufacturing, and competitive relationships
    described in external company disclosures.

    Do not confuse discovery with verification.

    The Relationship Verification Agent is responsible
    for independently validating every discovered candidate.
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

        verified_result = {
            **candidate,
            **result
        }
        if result["verification_status"] == "verified":
            verified_relationships.append(verified_result)

        elif result["verification_status"] == "uncertain":
            uncertain_relationships.append(verified_result)

    return {
        "verified_relationships": verified_relationships,
        "uncertain_relationships": uncertain_relationships,
    }
