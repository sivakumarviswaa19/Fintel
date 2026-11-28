from pydantic import BaseModel
from datetime import datetime
import json
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os
load_dotenv()

class ExtractedEvent(BaseModel):
    event_type:str
    title:str
    summary:str
    company_ticker:str
    occurred_at:datetime|None=None
    source_url:str|None=None

    evidence:str


class EventExtractionResult(BaseModel):
    events:list[ExtractedEvent]


llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))
extractor_llm=llm.with_structured_output(EventExtractionResult)

def extract_events(ticker: str, verified_findings: list):
    """Extract the verified events from the verified findings list"""

    supported_findings=[
        finding for finding in verified_findings if finding.get("verification",{}).get("status")=="supported"
    ]
    if not supported_findings:
        return EventExtractionResult(events=[])

    EVENT_EXTRACTION_PROMPT = """
    You are the Financial Event Extraction Agent for Fintel,
    a verified portfolio intelligence system.

    Your task is to identify and extract significant financial events
    from the supplied research findings.

    The findings have already been assessed by a Verification Agent.
    Your responsibility is EVENT EXTRACTION, not verification.

    --------------------------------------------------
    INPUT
    --------------------------------------------------
    Company Ticker:
    {ticker}

    Verified Research Findings:
    {verified_findings}

    --------------------------------------------------
    OBJECTIVE
    --------------------------------------------------

    Convert supported research findings into structured financial events
    that can later be stored in a Neo4j knowledge graph.
    Only extract events that represent meaningful developments
    affecting the company.

    --------------------------------------------------
    EVENT CATEGORIES
    --------------------------------------------------

    Classify events using one of the following types:

    1. EARNINGS
       - Quarterly or annual financial results
       - Significant revenue or profit announcements
    2. ACQUISITION
       - Mergers, acquisitions, or divestitures
    3. DIVIDEND
       - Dividend declarations or changes
    4. MANAGEMENT_CHANGE
       - CEO, CFO, or other major leadership changes
    5. REGULATORY_ACTION
       - Regulatory investigations, penalties, or approvals
    6. MAJOR_INVESTMENT
       - Significant capital expenditure or expansion announcements
    7. ANALYST_ACTION
       - Analyst upgrades, downgrades, or price-target revisions
    8. CORPORATE_ACTION
       - Stock splits, buybacks, or restructuring
    9. OTHER
       - Other significant financial developments supported by evidence

    --------------------------------------------------
    EXTRACTION RULES
    --------------------------------------------------
    1. Use ONLY the supplied research findings.
       Never introduce external knowledge.
    2. Extract events only from findings whose verification
       status is "supported".
    3. Do not extract events from findings marked
       "insufficient" or "contradicted".
    4. Ignore routine price fluctuations, general market commentary,
       speculation, and insignificant developments.
    5. Do not invent events, company names, dates, numbers,
       or source URLs.

    6. Each event must have:
       - event_type
       - title
       - summary
       - company_ticker
       - occurred_at
       - source_url
       - evidence

    7. If the event date is unavailable, set occurred_at to null.
    8. If the source URL is unavailable, set source_url to null.
    9. Preserve important numerical values, dates,
       and company names exactly as provided.
    10. Preserve the factual evidence supporting each event.
        Do not replace evidence with unsupported interpretations.
    11. If multiple findings describe the SAME underlying event,
        combine them into one event.
    12. If findings describe DIFFERENT events,
        extract them separately.
    13. Do not infer causation between financial events
        and stock price movements.
    14. Do not assign verification status, confidence scores,
        event IDs, or Neo4j relationships.
    15. If no significant financial events are identified,
        return an empty events list.
    --------------------------------------------------
    OUTPUT GUIDELINES
    --------------------------------------------------

    For every extracted event:
    event_type:
        One of the predefined event categories.

    title:
        A concise factual title describing the event.

    summary:
        A short 1-2 sentence explanation containing
        the most important factual details.

    company_ticker:
        The supplied company ticker.

    occurred_at:
        The event's actual occurrence date and time,
        only when explicitly supported by the evidence.
        Otherwise null.
        Do not substitute publication or discovery dates.

    source_url:
        The original supporting source URL, if available.
        Otherwise null.

    evidence:
        The specific supplied evidence supporting the event.
        Preserve important factual details.

    --------------------------------------------------
    IMPORTANT
    --------------------------------------------------

    Your output must conform exactly to the provided
    EventExtractionResult Pydantic schema.

    Do not include explanations, markdown, or additional fields.

    Do not perform verification, web searches,
    or knowledge graph operations.

    Your only responsibility is:

    SUPPORTED FINDINGS -> STRUCTURED FINANCIAL EVENTS
    """

    prompt = EVENT_EXTRACTION_PROMPT.format(
        ticker=ticker,
        verified_findings=json.dumps(supported_findings, default=str)
    )
    response=extractor_llm.invoke(EVENT_EXTRACTION_PROMPT).content
    return response




