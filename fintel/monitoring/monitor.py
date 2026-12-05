from database.queries import *
from fintel.research_agent.finance_mcp import *
import asyncio
import json

from fintel.research_agent.agents import get_validated_stock_info
from database.state_management.comparison import compare_price_state
from fintel.research_agent.filing import *
from fintel.monitoring.provider import get_twelve_data_price

from datetime import timezone,datetime

from dotenv import load_dotenv
load_dotenv()
import os

from langchain_openai import ChatOpenAI

llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

def has_price_changed(old_state,current_price):

    if old_state is None:
        return True
    old_price=old_state["last_price"]
    if current_price!=old_price:
        return True
    return False


async def get_unprocessed_news(ticker:str,user_id:str) -> list:
    news=await get_news(ticker)

    unprocessed=[]
    for article in news:
        article_id=article.get("url")
        if not article_id:
            continue
        if not is_news_processed(user_id,ticker,article_id):
            unprocessed.append(article)

    return unprocessed

def detect_changes(old_state, current_state):

    if old_state is None:
        return {
            "price_changed": False,
            "news_changed": False,
            "filing_changed": False,
            "price_comparison": None
        }

    price_comparison = compare_price_state(old_state,current_state)

    return {
        "price_changed": (price_comparison["changed"]and price_comparison["new_quote"]),
        "news_changed": bool(current_state["unprocessed_news"]),
        "filing_changed": bool(current_state["unprocessed_filings"]),
        "price_comparison": price_comparison
    }

def check_price_triggers(user_id,ticker,current_price):

    triggers=get_active_trigger_for_user(user_id)
    triggered=[]

    for trigger in triggers:
        if trigger["ticker"]!=ticker:
            continue

        t_price=float(trigger["trigger_price"])
        condition=trigger["condition"]
        condition_met=False
        if condition == "above" and current_price >= t_price:
            condition_met=True

        elif condition == "below" and current_price <= t_price:
            condition_met=True
        else:
            continue
        is_triggered=trigger.get("is_triggered",False)
        if condition_met and not is_triggered:
            triggered.append(trigger)
        elif not condition_met and is_triggered:
            reset_trigger_state(trigger["id"])

    return triggered


def get_unprocessed_filing(ticker,user_id,company_name=None):
    filings=get_filings(ticker,company_name)

    unprocessed=[]

    for filing in filings:
        filing_id=filing["filing_id"]
        if not is_filing_processed(user_id,ticker,filing_id):
            unprocessed.append(filing)
    return unprocessed

async def get_current_state(ticker,user_id):

    stock_info=await get_validated_stock_info(ticker)
    company_name = stock_info.get("company_name")
    if not stock_info["valid"]:
        raise ValueError(f"Invalid stock data: {stock_info['errors']}")

    snapshot=stock_info.get("snapshot")

    current_price=snapshot.get("current_price")

    if current_price is None:
        current_price = stock_info.get("regularMarketPrice")

    if current_price is None:
        raise ValueError(f"No current price available for {ticker}")

    price_timestamp=snapshot.get("price_timestamp")

    unprocessed_news=await get_unprocessed_news(ticker,user_id)
    try:
        unprocessed_filings = await asyncio.to_thread(get_unprocessed_filing, ticker, user_id,company_name)

    except Exception as e:
        print(f"[FILING RETRIEVAL FAILED] {ticker}: {e}")
        unprocessed_filings = []

    ticker=snapshot.get("ticker")
    return {"ticker":ticker,"last_price":current_price,"unprocessed_news":unprocessed_news,
            "unprocessed_filings":unprocessed_filings,"price_timestamp":price_timestamp,
            "price_monitoring_allowed":stock_info["price_monitoring_allowed"]}

async def process_ticker(ticker, user_id):

    research = False
    old_state = get_ticker_state(user_id, ticker)
    is_ticker_new=old_state is None

    try:
        current_state = await get_current_state(ticker, user_id)

    except Exception as e:
        print(f"[TICKER SKIPPED] {ticker}: {type(e).__name__}: {e}")

        return False, {
            "deterministic_signals": {},
            "news": [],
            "filings": [],
            "error": str(e)
        }

    if old_state is None:

        upsert_ticker_state(
            user_id,
            ticker,
            current_state["last_price"],
            datetime.now(timezone.utc).isoformat(),
            current_state["price_timestamp"]
        )

        old_state = {
            "last_price": current_state["last_price"],
            "last_checked_at": datetime.now(timezone.utc).isoformat(),
            "price_timestamp": current_state["price_timestamp"]
        }

    if current_state["price_monitoring_allowed"]:
        change = detect_changes(old_state, current_state)
    else:
        change = {
            "price_changed": False,
            "news_changed": bool(current_state["unprocessed_news"]),
            "filing_changed": bool(current_state["unprocessed_filings"]),
            "price_comparison": None
        }

    PRICE_THRESHOLD = 5

    old_price = old_state["last_price"]
    current_price = current_state["last_price"]

    triggered_triggers = (
        check_price_triggers(user_id, ticker, current_price)
        if current_state["price_monitoring_allowed"]
        else []
    )

    price_comparison = change["price_comparison"] or {}

    pct = price_comparison.get("percentage_difference")

    price_change_pct = abs(float(pct)) if pct is not None else 0.0

    is_sig = (
        change["price_changed"]
        and price_change_pct >= PRICE_THRESHOLD
    )

    deterministic_signals = {
        "current_price": current_price,
        "old_price": old_price,
        "price_change_pct": price_change_pct,
        "price_significant": is_sig,
        "triggered_triggers": triggered_triggers
    }

    should_investigate = (
        is_ticker_new or
        is_sig
        or change["news_changed"]
        or change["filing_changed"]
        or bool(triggered_triggers)
    )

    material_news, material_filings = [], []
    analyzed_filings = []

    if should_investigate:

        for filing in current_state["unprocessed_filings"]:
            try:
                analysis = await analyze_filing(filing)

                analyzed_filings.append({
                    **filing,
                    "analysis": analysis
                })

            except Exception as e:
                print(
                    f"Filing analysis failed: "
                    f"{filing['filing_id']} - {e}"
                )

                analyzed_filings.append({
                    **filing,
                    "analysis": None,
                    "analysis_error": str(e)
                })

        current_state["unprocessed_filings"] = analyzed_filings

        event = create_event(ticker,old_state,current_state,change,deterministic_signals)
        materiality = materiality_filter_agent(ticker,old_state,current_state,change,deterministic_signals)

        if is_ticker_new:

            research = True

            material_news = current_state["unprocessed_news"]
            material_filings = current_state["unprocessed_filings"]

        elif materiality["material"]:

            research = True
            filing_ids = set(materiality.get("material_filing_ids", []))
            news_ids = set(materiality.get("material_news_ids", []))

            material_filings = [
                filing
                for filing in current_state["unprocessed_filings"]
                if filing["filing_id"] in filing_ids
            ]

            material_news = [
                article
                for article in current_state["unprocessed_news"]
                if article["url"] in news_ids
            ]

    upsert_ticker_state(
        user_id,
        ticker,
        current_state["last_price"],
        datetime.now(timezone.utc).isoformat(),
        current_state["price_timestamp"]
    )

    return research, {
        "deterministic_signals": deterministic_signals,
        "news": material_news,
        "filings": material_filings,
        "news_to_mark": current_state["unprocessed_news"],
        "filings_to_mark": current_state["unprocessed_filings"]
    }

def create_event(ticker,old_state,new_state,changes,deterministic_signals):
    return {
        "ticker": ticker,
        "old_state": old_state,
        "current_state": new_state,
        "changes": changes,
        "deterministic_signals": deterministic_signals
    }


def materiality_filter_agent(ticker,old_state,new_state,changes,deterministic_signals):
    prompt = f"""
    You are the Materiality Filter Agent for Fintel,
    a verified financial monitoring and portfolio intelligence system.

    Your ONLY responsibility is to determine whether newly detected
    financial developments warrant deeper investigation.

    You are NOT a research agent, verification agent, or financial advisor.

    You must NOT:
    - Perform external research.
    - Verify financial claims independently.
    - Invent missing information.
    - Recommend buying, selling, or holding stocks.
    - Assume news or filings caused price movements.
    - Generate user notifications.

    ==================================================
    INPUT
    ==================================================

    You receive:

    1. ticker
    2. old_state
    3. current_state
    4. changes
    5. deterministic_signals

    CURRENT STATE contains:

    - last_price
    - price_timestamp
    - unprocessed_news
    - unprocessed_filings

    Each news article may contain:

    {{
        "title": "...",
        "summary": "...",
        "url": "..."
    }}

    Each filing may contain:

    {{
        "filing_id": "...",
        "ticker": "...",
        "title": "...",
        "filing_type": "...",
        "summary": "...",
        "published_at": "...",
        "url": "...",
        "source": "SEC or NSE",
        "analysis": {{
            "filing_id": "...",
            "ticker": "...",
            "event_type": "...",
            "summary": "...",
            "key_facts": [
                {{
                    "fact": "...",
                    "evidence": "Exact excerpt from the filing"
                }}
            ],
            "financial_impact": {{
                "description": "...",
                "impact_type": "confirmed | potential | unknown"
            }},
            "potential_materiality": "high | medium | low",
            "materiality_reason": "...",
            "data_gaps": [],
            "source_url": "..."
        }}
    }}

    The analysis field is generated by the Filing Analysis Agent
    using the actual SEC/NSE document contents.

    The analysis may be null if document extraction or analysis failed.

    Treat all filing analyses as preliminary interpretations,
    not independently verified facts.

    CHANGES contains:

    - price_changed
    - news_changed
    - filing_changed
    - price_comparison

    DETERMINISTIC SIGNALS contains:

    - current_price
    - old_price
    - price_change_pct
    - price_significant
    - triggered_triggers

    ==================================================
    MATERIALITY EVALUATION
    ==================================================

    Evaluate ALL available signals.

    1. SIGNIFICANT PRICE MOVEMENTS

    If price_significant is true:

    - Set material=true.
    - Trust the deterministic monitoring layer.
    - Do not recalculate price significance.
    - Do not speculate about the cause.

    A significant price movement is sufficient to trigger
    deeper investigation.

    However, do NOT automatically classify unrelated news
    or filings as material because the price moved.

    2. FINANCIAL NEWS

    If news_changed is true:

    Evaluate ALL articles in unprocessed_news individually.

    Potentially material developments include:

    - Earnings surprises or financial results.
    - Significant revenue, profit, or guidance changes.
    - Mergers, acquisitions, and divestitures.
    - Major contracts, partnerships, or investments.
    - Significant debt or financing developments.
    - Bankruptcy or financial distress.
    - Major leadership changes.
    - Regulatory investigations or legal judgments.
    - Significant operational disruptions.
    - Major cybersecurity incidents.
    - Significant analyst upgrades or downgrades.

    Generally non-material developments include:

    - Generic market commentary.
    - Routine stock price summaries.
    - Promotional articles.
    - Minor product updates.
    - Repeated or outdated information.
    - Speculative price predictions without new evidence.

    Do not automatically classify every article as material.

    Select only articles that warrant deeper research.

    3. COMPANY FILINGS

    If filing_changed is true:

    Evaluate ALL filings in unprocessed_filings individually.

    Use the following information:

    METADATA:
    - title
    - filing_type
    - summary
    - published_at
    - source

    STRUCTURED DOCUMENT ANALYSIS:
    - analysis.event_type
    - analysis.summary
    - analysis.key_facts
    - analysis.financial_impact
    - analysis.potential_materiality
    - analysis.materiality_reason
    - analysis.data_gaps

    IMPORTANT:

    The structured analysis contains information extracted
    from the actual SEC/NSE filing document.

    Prioritize specific extracted facts and supporting evidence
    over vague filing titles or filing types.

    Do NOT blindly accept the preliminary materiality
    classification provided by the Filing Analysis Agent.

    Make an independent materiality decision based on:
    - The significance of the disclosed event.
    - Financial figures and their magnitude.
    - Potential operational or financial consequences.
    - Whether the disclosure represents a meaningful development.
    - The strength and completeness of the available evidence.

    A filing classified as "high" by the Filing Analysis Agent
    is NOT automatically material.

    A filing classified as "low" may still warrant investigation
    if its extracted facts reveal a significant development.

    POTENTIALLY MATERIAL SEC FILINGS:

    - 8-K disclosures describing significant corporate events.
    - 10-K and 10-Q reports containing meaningful financial developments.
    - Significant mergers or acquisitions.
    - Major financing or debt developments.
    - Bankruptcy or restructuring.
    - Material litigation or regulatory actions.
    - Significant insider transactions supported by details.

    POTENTIALLY MATERIAL NSE FILINGS:

    - Financial results and earnings announcements.
    - Major corporate announcements.
    - Mergers and acquisitions.
    - Significant contracts or investments.
    - Dividend or capital restructuring announcements.
    - Regulatory actions.
    - Major management changes.
    - Significant operational developments.

    GENERALLY NON-MATERIAL FILINGS:

    - Routine investor meeting disclosures.
    - Minor administrative updates.
    - Routine procedural disclosures.
    - Repeated announcements without new information.
    - Filings without evidence of meaningful financial
      or operational developments.

    IMPORTANT RULES:

    A new filing does NOT automatically mean material=true.

    A filing type alone does NOT establish materiality.

    For example:
    An SEC 8-K may describe either a significant acquisition
    or a routine administrative development.

    Likewise, an NSE filing titled "Updates" may contain
    important financial information.

    Always prioritize the actual disclosed facts.

    If analysis is unavailable or null:

    - Evaluate the available filing metadata.
    - Do not invent the missing contents.
    - If the filing could contain a significant development,
      select it for deeper investigation.
    - Use lower confidence when evidence is insufficient.
    - Do not automatically classify missing analysis as non-material.

    If analysis contains data_gaps:

    - Consider whether missing exhibits, attachments, or figures
      could materially affect the assessment.
    - Avoid making unsupported conclusions.
    - Escalate potentially important filings when necessary.

    4. USER-DEFINED PRICE TRIGGERS

    If triggered_triggers is not empty:

    Set material=true.

    A user-configured price condition has been satisfied.

    Do not interpret this as evidence of a fundamental
    financial development.

    Do not automatically select unrelated news or filings.

    5. MULTIPLE SIGNALS

    Evaluate news, filings, and price movements together.

    If any signal is potentially material:
    Set material=true.

    However:

    - Do not assume causation between signals.
    - Do not treat multiple routine signals as automatically material.
    - Do not invent relationships between events.
    - Do not select unrelated filings or articles merely
      because another signal is material.

    ==================================================
    DECISION RULES
    ==================================================

    Return material=true when ANY of the following is true:

    - price_significant is true.
    - At least one user-defined trigger is satisfied.
    - At least one news article warrants deeper investigation.
    - At least one filing warrants deeper investigation.

    Return material=false ONLY when:

    - No significant price movement exists.
    - No user-defined trigger is satisfied.
    - No news article warrants investigation.
    - No filing warrants investigation.

    If information is incomplete:

    - Do not invent missing details.
    - Use an appropriate confidence level.
    - Escalate potentially significant developments
      when deeper investigation is justified.

    Evaluate materiality separately for each news article
    and each filing before making the overall decision.

    ==================================================
    CONFIDENCE
    ==================================================

    HIGH:
    Strong evidence supports the materiality decision.

    MEDIUM:
    Potentially significant information exists,
    but some details remain uncertain.

    LOW:
    Available information is ambiguous or insufficient.

    Confidence refers to the materiality decision,
    NOT the factual accuracy of the information.

    ==================================================
    OUTPUT REQUIREMENTS
    ==================================================

    material_filing_ids:

    - Return filing IDs that warrant deeper research.
    - Only use filing_id values present in unprocessed_filings.
    - Preserve the exact filing_id values.
    - Return [] if no filings warrant research.

    material_news_ids:

    - Return URLs of news articles that warrant deeper research.
    - Only use URLs present in unprocessed_news.
    - Preserve the exact URLs.
    - Return [] if no articles warrant research.

    Always return BOTH arrays.

    If material=true solely because of a price movement
    or user-defined trigger, both arrays may be empty.

    Do not include non-material filings or articles.

    Do not fabricate filing IDs or news URLs.

    ==================================================
    OUTPUT FORMAT
    ==================================================

    Return ONLY valid JSON:

    {{
        "material": true,
        "confidence": "high",
        "reason": "A significant acquisition was disclosed.",
        "material_filing_ids": ["106866520"],
        "material_news_ids": []
    }}

    STRICT OUTPUT RULES:

    - material must be a boolean.
    - confidence must be "high", "medium", or "low".
    - reason must be concise and factual.
    - material_filing_ids must be an array of strings.
    - material_news_ids must be an array of strings.
    - Return both arrays even when empty.
    - Do not include additional fields.
    - Do not include markdown.
    - Do not include investment recommendations.

    ==================================================
    ACTUAL INPUT
    ==================================================

    Ticker:
    {ticker}

    Old State:
    {old_state}

    Current State:
    {new_state}

    Changes:
    {changes}

    Deterministic Signals:
    {deterministic_signals}

    ==================================================
    FINAL INSTRUCTION
    ==================================================

    Evaluate each new filing and news article independently.

    For filings, prioritize the structured document analysis
    and its supporting evidence over filing metadata.

    Select only developments that genuinely warrant
    deeper financial research.

    Do not assume materiality based solely on the existence
    of a filing, news article, or unrelated price movement.

    Return the final JSON decision only.
    """

    response=llm.invoke(prompt).content
    response=response.replace("```json","").replace("```","").strip()
    return json.loads(response)








