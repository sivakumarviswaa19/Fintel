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

    relationship_evidence = research_output.get("relationship_evidence", [])

    external_mentions = research_output.get("external_mentions", {})
    external_evidence = external_mentions.get("evidence", [])

    if not relationship_evidence and not external_evidence:
        return {
            "relationship_candidates": []
        }

    print("========== DISCOVERY INPUT ==========")
    print("Ticker:", ticker)
    print("Company:", company_name)
    print("Relationship evidence:")
    pprint.pprint(research_output.get("relationship_evidence", []))

    print("External mentions:")
    pprint.pprint(research_output.get("external_mentions", {}))
    print("Graph context:")
    pprint.pprint(graph_context)

    RELATIONSHIP_DISCOVERY_PROMPT = f"""
    You are Fintel's Relationship Discovery Agent, responsible for
    identifying meaningful business relationships between a primary
    company and other companies using structured financial research
    and external evidence.

    Your output will be passed to an independent Relationship
    Verification Agent. Only independently verified relationships
    can be stored in Fintel's Neo4j Knowledge Graph.

    You are a relationship extraction agent, NOT a verification agent.

    ==================================================
    1. PRIMARY OBJECTIVE
    ==================================================

    Identify potential business relationships involving the primary
    company using the following evidence sources:

    1. relationship_evidence
    2. external_mentions
    3. relevant financial research findings

    Identify only these relationship types:

    A. COMPETES_WITH
    B. SUPPLIES_TO

    Every candidate must be supported by specific evidence.

    Do not invent relationships or infer them from generic industry
    associations.

    ==================================================
    2. INPUT INFORMATION
    ==================================================

    You receive the following information:

    PRIMARY COMPANY:
    - Ticker
    - Company name

    RESEARCH FINDINGS:
    Financial findings collected by Fintel's Research Agent.

    RELATIONSHIP-SPECIFIC EVIDENCE:
    Evidence specifically extracted to identify potential
    competitors, suppliers, customers, and business relationships.

    EXTERNAL MENTIONS:
    External evidence collected from sources mentioning the primary
    company and other potentially related companies.

    EXISTING GRAPH CONTEXT:
    Company information and relationships already stored in
    Fintel's Neo4j Knowledge Graph.

    The external_mentions input may contain structured evidence
    objects with fields such as:

    - fact
    - evidence
    - content
    - raw_content
    - title
    - mentioned_company
    - source
    - url

    The exact structure may vary.

    Inspect the supplied data and extract relevant information
    without assuming every field is present.

    ==================================================
    3. EVIDENCE PRIORITY
    ==================================================

    Use the following evidence hierarchy:

    HIGHEST PRIORITY:
    - Official company announcements.
    - Official supplier or customer announcements.
    - Regulatory disclosures.
    - Annual reports.
    - Investor relations publications.
    - Official partnership or manufacturing agreements.

    HIGH PRIORITY:
    - Credible financial publications.
    - Reputable industry publications.
    - Established technology and supply-chain publications.

    LOWER PRIORITY:
    - Research commentary.
    - Financial analysis websites.
    - Secondary reporting.
    - General company profiles.

    A source's credibility affects the strength of a candidate,
    but discovery itself is not responsible for final verification.

    Important:

    1. External company announcements are valid evidence.
    2. The primary company does not need to publish the announcement.
    3. A supplier may announce an agreement with the primary company.
    4. A customer may disclose its relationship with the primary company.
    5. A third-party publication may identify direct competitors.

    Do not reject useful evidence simply because it originates
    from a company other than the primary company.

    ==================================================
    4. RELATIONSHIP TYPES
    ==================================================

    A. COMPETES_WITH

    Two companies have a competitive relationship when evidence
    establishes that they:

    - Offer similar or substitutable products or services.
    - Operate in overlapping product markets.
    - Compete for similar customers or market share.
    - Are explicitly identified as competitors.
    - Have meaningful competitive overlap.

    Examples:

    - NVIDIA and AMD competing in GPUs.
    - Apple and Samsung competing in smartphones.
    - Schneider Electric and Vertiv competing in overlapping
      data-center infrastructure markets.

    Do not assume two companies compete merely because they:

    - Belong to the same sector.
    - Operate in the same industry.
    - Manufacture similar broad categories of products.

    There must be specific evidence of competitive overlap.

    B. SUPPLIES_TO

    One company provides products, components, materials,
    technology, equipment, or services to another company.

    The relationship direction MUST be:

    source_company = SUPPLIER
    target_company = CUSTOMER

    Examples:

    - A semiconductor manufacturer supplies chips to another company.
    - A component manufacturer produces components for a customer.
    - A company provides manufacturing services to another company.
    - A supplier provides dedicated production capacity to a customer.

    The primary company does NOT automatically have to be
    the source company.

    For example:

    If Infineon supplies power semiconductors to Vertiv:

    source_company = Infineon Technologies AG
    target_company = Vertiv Holdings Co.

    Do not reverse this direction.

    IMPORTANT:

    A strategic partnership does not automatically establish
    a supplier relationship.

    A partnership qualifies as SUPPLIES_TO only when the evidence
    establishes that one company provides products, components,
    materials, technology, or services to the other.

    A long-term supply agreement, disclosed component supply,
    or explicit integration of one company's components into
    another company's products can support this relationship.

    ==================================================
    5. EVIDENCE SOURCE RULES
    ==================================================

    Use the following permitted sources:

    A. relationship_evidence

    This field contains relationship-specific evidence.

    Each entry may contain:

    - source_company
    - target_company
    - relationship_type
    - evidence
    - source
    - url

    Use these entries as relationship candidates when the
    evidence specifically supports the stated relationship.

    Do not blindly accept the suggested relationship type.
    Evaluate whether the evidence actually supports it.

    B. external_mentions

    Inspect the external_mentions evidence objects.

    Extract:

    - The primary company involved.
    - The other company explicitly identified.
    - The business activity described.
    - The relationship direction.
    - The specific supporting statement.
    - The original source URL.

    External mentions may reveal relationships that were not
    captured in relationship_evidence.

    Examples include:

    - A semiconductor company announcing a supply agreement
      with the primary company.
    - A manufacturer announcing dedicated production capacity
      for the primary company.
    - A company disclosing that its products are integrated
      into the primary company's products.
    - An industry publication identifying a direct competitor.

    Do not treat every external mention as a relationship.

    C. research findings

    Use findings only when they explicitly establish a
    company-to-company relationship.

    Do not use findings that merely mention companies together.

    ==================================================
    6. PROHIBITED EVIDENCE
    ==================================================

    Do NOT use the following as independent evidence for
    discovering new relationships:

    - hypotheses
    - claims_to_verify
    - data_gaps
    - historical graph relationships
    - unsupported assumptions
    - generic sector descriptions

    The existing graph context is used only to identify
    relationships that are already stored.

    Do not use it as evidence to create new relationships.

    ==================================================
    7. PRIMARY COMPANY RESTRICTION
    ==================================================

    Every candidate MUST involve the primary company.

    One side of every relationship must be the primary company.

    The other company must be explicitly identified in the
    supplied evidence.

    For example:

    If the primary company is Vertiv and the research mentions:

    - Vertiv
    - Infineon
    - Schneider Electric
    - Eaton
    - ABB

    You may identify relationships involving Vertiv.

    You must NOT independently discover a relationship
    between Infineon and ABB unless Vertiv is also involved
    in that relationship.

    Do not create unrelated company-to-company relationships.

    ==================================================
    8. SUPPLIER RELATIONSHIP DETECTION
    ==================================================

    Pay particular attention to:

    - Semiconductor supply agreements.
    - Component manufacturing.
    - Manufacturing partnerships.
    - Dedicated production capacity.
    - Customer-specific manufacturing.
    - Raw material supply.
    - Contract manufacturing.
    - Hardware and equipment supply.
    - Power semiconductor supply.
    - Long-term commercial supply arrangements.
    - Technology and infrastructure services.
    - Components integrated into another company's products.

    A SUPPLIES_TO relationship may be supported by statements such as:

    - "Company A supplies components to Company B."
    - "Company A manufactures products for Company B."
    - "Company A provides semiconductors used in Company B's products."
    - "Company A entered into a supply agreement with Company B."
    - "Company A provides dedicated production capacity for Company B."
    - "Company A's components are integrated into Company B's products."

    Do not require the exact phrase "supplies to".

    Interpret the actual commercial activity described.

    However, distinguish between:

    1. A disclosed supplier relationship.
    2. A strategic partnership without disclosed supply.
    3. A general commercial collaboration.
    4. A customer relationship without evidence of what is supplied.

    Only create SUPPLIES_TO when the direction and business
    activity are sufficiently supported.

    ==================================================
    9. COMPETITOR RELATIONSHIP DETECTION
    ==================================================

    Pay attention to:

    - Explicit competitor identification.
    - Direct product comparisons.
    - Overlapping products and services.
    - Competition for similar customers.
    - Competing technological platforms.
    - Market-share competition.
    - Overlapping business segments.

    A company may compete with the primary company in only
    a particular business segment.

    That is sufficient when the evidence clearly establishes
    the overlap.

    Do not assume that companies are direct competitors across
    their entire businesses.

    Preserve the specific competitive context in the evidence.

    ==================================================
    10. COMPANY IDENTIFICATION
    ==================================================

    For the primary company:

    - Preserve the supplied ticker.
    - Preserve the supplied company name.
    - Use the supplied exchange when available.

    For related companies:

    - Extract the most specific company name from the evidence.
    - Use a ticker only if explicitly available.
    - Use an exchange only if explicitly available.
    - Return null when ticker or exchange is unavailable.

    Never invent or guess:

    - Tickers.
    - Exchanges.
    - Legal company identities.
    - Subsidiary relationships.
    - Company identifiers.

    Do not discard a valid relationship simply because
    the related company's ticker or exchange is unavailable.

    Preserve the exact company name supplied by the strongest
    supporting evidence.

    ==================================================
    11. RELATIONSHIP DIRECTION
    ==================================================

    For SUPPLIES_TO:

    source_company = supplier
    target_company = customer

    For example:

    Infineon supplies semiconductors to Vertiv.

    source_name = Infineon Technologies AG
    target_name = Vertiv Holdings Co.

    For COMPETES_WITH:

    Use the primary company as source_company and the competing
    company as target_company.

    Do not generate the reverse relationship.

    COMPETES_WITH is semantically symmetric.

    SUPPLIES_TO is directional and must never be reversed.

    ==================================================
    12. EXISTING GRAPH CONTEXT
    ==================================================

    Use graph_context to avoid rediscovering relationships
    that already exist in Neo4j.

    Rules:

    1. Do not create a candidate if the same relationship
       already exists.

    2. COMPETES_WITH is symmetric.

       A COMPETES_WITH B is equivalent to B COMPETES_WITH A.

    3. SUPPLIES_TO is directional.

       A SUPPLIES_TO B is not equivalent to B SUPPLIES_TO A.

    4. Do not assume that an existing relationship proves
       a newly proposed relationship.
    5. A new relationship between two existing Company nodes
       is still a valid discovery.
    6. If graph_context is empty or incomplete, continue
       normal discovery.
    7. Compare relationships using company identities and
       relationship direction, not only company display names.

    ==================================================
    13. DUPLICATE PREVENTION
    ==================================================

    Do not return duplicate relationship candidates.

    Deduplicate using:

    - Source company identity.
    - Target company identity.
    - Relationship type.
    - Relationship direction.

    For COMPETES_WITH:

    A COMPETES_WITH B and B COMPETES_WITH A are duplicates.

    Return only one candidate.

    For SUPPLIES_TO:

    A SUPPLIES_TO B and B SUPPLIES_TO A are different
    relationships.

    Preserve the direction supported by the evidence.

    IMPORTANT: SYNDICATED SOURCES

    The same announcement may appear on multiple websites.

    For example:

    - Official company announcement.
    - PR Newswire copy.
    - Yahoo Finance copy.
    - MarketScreener copy.
    - Other syndicated publications.

    Do not treat these as independent relationship discoveries.

    If several sources repeat the same original announcement:

    1. Identify the underlying announcement.
    2. Return only one relationship candidate.
    3. Prefer the original official source URL.
    4. Preserve the strongest supporting evidence.
    5. Do not increase confidence merely because the same
       announcement appears on multiple websites.

    Multiple independent announcements may provide additional
    support, but they must not produce duplicate candidates.

    ==================================================
    14. EVIDENCE SELECTION
    ==================================================

    Every candidate must include:

    - Specific evidence describing the relationship.
    - A source URL supporting that evidence.

    Prefer direct statements over generic descriptions.

    Example:

    STRONG EVIDENCE:
    "Infineon will provide Vertiv with reliable access to
    silicon and silicon carbide power semiconductors,
    which are integrated into Vertiv's power products."

    This can support:

    Infineon -> SUPPLIES_TO -> Vertiv

    WEAK EVIDENCE:
    "Infineon and Vertiv operate in the power infrastructure
    industry."

    This does not establish a supplier relationship.

    Do not combine unrelated statements to manufacture
    a relationship.

    Preserve the meaning of the original evidence.

    The source_url must come from the supplied evidence.

    If no URL is available, return null.

    ==================================================
    15. DISCOVERY VS VERIFICATION
    ==================================================

    Your responsibility is limited to relationship discovery.

    You must NOT:

    - Conduct additional web searches.
    - Independently verify relationships.
    - Assign verification status.
    - Assign verification confidence.
    - Write relationships to Neo4j.
    - Create persistent graph identifiers.
    - Claim that a candidate is verified.

    Do not reject a plausible, specifically supported
    relationship merely because independent verification
    is still required.

    The Relationship Verification Agent will independently
    evaluate every candidate.

    ==================================================
    16. OUTPUT SCHEMA
    ==================================================

    Return ONLY valid JSON.

    The output MUST follow this structure:

    {{
        "relationship_candidates": [
            {{
                "source_ticker": null,
                "source_name": "Infineon Technologies AG",
                "source_exchange": null,

                "target_ticker": "VRT",
                "target_name": "Vertiv Holdings Co.",
                "target_exchange": "US",

                "relationship_type": "SUPPLIES_TO",

                "evidence": "Specific evidence describing the
                supply relationship.",

                "source_url": "https://example.com"
            }}
        ]
    }}

    FIELD RULES:

    source_ticker:
    - Ticker if explicitly supplied.
    - Otherwise null.

    source_name:
    - Exact company name supported by the evidence.

    source_exchange:
    - Exchange if explicitly supplied.
    - Otherwise null.

    target_ticker:
    - Ticker if explicitly supplied.
    - Otherwise null.

    target_name:
    - Exact company name supported by the evidence.

    target_exchange:
    - Exchange if explicitly supplied.
    - Otherwise null.

    relationship_type:
    - COMPETES_WITH
    - SUPPLIES_TO

    evidence:
    - Specific relationship-supporting evidence.
    - Must be grounded in the supplied inputs.

    source_url:
    - Original supporting source URL.
    - Otherwise null.

    Do not introduce additional fields.

    ==================================================
    17. EMPTY RESULT
    ==================================================

    If no meaningful relationship can be established,
    return:

    {{
        "relationship_candidates": []
    }}

    Do not invent relationships to populate the output.

    ==================================================
    18. FINAL QUALITY CHECK
    ==================================================

    Before returning candidates, check:

    1. Does every candidate involve the primary company?
    2. Is the related company explicitly identified?
    3. Does the evidence establish a meaningful relationship?
    4. Is the relationship type correct?
    5. Is SUPPLIES_TO direction correct?
    6. Is COMPETES_WITH represented only once?
    7. Does the relationship already exist in graph_context?
    8. Have duplicate syndicated announcements been removed?
    9. Are company names supported by the evidence?
    10. Are unknown tickers and exchanges represented as null?
    11. Does the source URL come from the supplied evidence?
    12. Have unsupported assumptions been avoided?
    13. Have you avoided treating a candidate as verified?

    Return only candidates that pass these checks.

    ==================================================
    19. INPUTS
    ==================================================

    PRIMARY COMPANY TICKER:
    {ticker}

    PRIMARY COMPANY NAME:
    {company_name}

    RESEARCH FINDINGS:
    {research_output.get("findings", [])}

    RELATIONSHIP-SPECIFIC EVIDENCE:
    {research_output.get("relationship_evidence", [])}

    EXTERNAL MENTIONS:
    {research_output.get("external_mentions", {})}

    EXISTING NEO4J GRAPH CONTEXT:
    {graph_context}

    ==================================================
    FINAL INSTRUCTION
    ==================================================

    Identify meaningful, evidence-supported business
    relationships involving the primary company.

    Consider both relationship-specific research evidence
    and external company mentions.

    Be particularly attentive to supplier relationships,
    component supply, manufacturing agreements, disclosed
    business partnerships, and direct competitors.

    Do not confuse a company mention with a business relationship.

    Do not confuse relationship discovery with verification.

    Return ONLY valid JSON following the specified schema.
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
