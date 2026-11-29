from datetime import datetime,timezone
from uuid import uuid4
from database.Knowledge_Graph.connection import Neo4jConnection
from hashlib import sha256

from database.Knowledge_Graph.ontology import Company,Sector,FinancialEvent,VerificationStatus,Source
from database.Knowledge_Graph.writer import create_company,create_financial_event,link_company_event,create_source,link_event_source


# -- GRAPH WRITER FUNCTIONS --
def get_verified_events(research_output,verification_output):
    events = research_output.get("events",[])
    findings=verification_output.get("verified_findings",[])

    verified_events=[]
    for event in events:
        event_id=event["event_id"]
        related_findings=[
            finding for finding in findings if finding.get("event_id") == event_id
        ]

        statuses=[finding.get("verification",{}).get("status") for finding in related_findings]

        if "supported" in statuses and "contradicted" not in statuses:
            verified_events.append(event)

    return verified_events

def store_company(tx,ticker,company_name,exchange):

    company=Company(
        company_id=f"{exchange}:{ticker}",
        name=company_name,
        ticker=ticker,
        exchange=exchange,
    )
    create_company(tx,company)
    return company.company_id

def store_financial_event(tx,ticker,event,confidence=0.8):
    event_key=event["event_key"]
    unique_key=f"{ticker}:{event_key}"
    event_id=sha256(unique_key.encode()).hexdigest()
    summary = (
            event.get("summary")
            or event.get("description")
            or event["subject"]
    )

    event_date=event.get("event_date")
    financial_event = FinancialEvent(
        event_id=event_id,
        event_type=event["event_type"],
        title=event["subject"],
        summary=summary,
        occurred_at=datetime.fromisoformat(event_date),
        discovered_at=datetime.now(timezone.utc),
        verification_status=VerificationStatus.VERIFIED,
        confidence=confidence
    )
    create_financial_event(tx,financial_event)
    return financial_event.event_id

def store_company_event_relationship(tx, company_id, event_id):

    link_company_event(tx, company_id, event_id)

def store_source(tx, event_id, url, title, publisher, published_at=None):
    if not url:
        return None
    source_id = sha256(url.strip().encode()).hexdigest()
    source=Source(
        source_id=source_id,
        url=url,
        title=title,
        publisher=publisher,
        published_at=published_at or datetime.now(timezone.utc),
    )
    create_source(tx,source)
    link_event_source(tx, source_id,event_id)

    return source_id

def store_verified_events(tx,ticker,company_name,exchange,research_output,verification_output):

    verified_events=get_verified_events(research_output,verification_output)
    if not verified_events:
        return []

    company_id=store_company(tx, ticker,company_name,exchange)
    stored_event_id=[]

    for event in verified_events:
        event_id=store_financial_event(tx, ticker,event,confidence=0.8)
        store_company_event_relationship(tx, company_id, event_id)

        related_findings = [
            finding for finding in verification_output.get("verified_findings", [])
            if finding.get("event_id") == event["event_id"] and finding.get("verification", {}).get("status") == "supported"
        ]

        for finding in related_findings:
            if finding.get("url"):
                store_source(tx,event_id=event_id,url=finding["url"],title=finding.get("claim", "Financial Evidence"),publisher=finding.get("source") or "Unknown")

        stored_event_id.append(event_id)
    return stored_event_id

def save_to_knowledge_graph(ticker,company_name,exchange,research_output,verification_output):

    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            stored_events=session.execute_write(
                store_verified_events,
                ticker,
                company_name,
                exchange,
                research_output,
                verification_output
            )
            return stored_events
    finally:
        db.close()

# -- GRAPH READER FUNCTIONS --

def get_company_context(tx, ticker, exchange=None, limit=10):

    company_id = f"{exchange}:{ticker}" if exchange else None

    query = """
    MATCH (c:Company)-[:EXPERIENCED]->(e:FinancialEvent)

    WHERE (
        ($company_id IS NOT NULL AND c.company_id = $company_id)
        OR
        ($company_id IS NULL AND c.ticker = $ticker)
    )

    OPTIONAL MATCH (e)-[:SUPPORTED_BY]->(s:Source)

    WITH e, collect(DISTINCT {
        title: s.title,
        url: s.url,
        publisher: s.publisher
    }) AS sources

    RETURN e.event_id AS event_id,
           e.event_type AS event_type,
           e.title AS title,
           e.summary AS summary,
           e.occurred_at AS occurred_at,
           e.verification_status AS verification_status,
           e.confidence AS confidence,
           sources

    ORDER BY occurred_at DESC
    LIMIT $limit
    """

    result = tx.run(
        query,
        company_id=company_id,
        ticker=ticker,
        limit=limit
    )

    return [record.data() for record in result]

def retrieve_company_context(ticker,exchange,type,limit=10):

    db=Neo4jConnection()


    try:
        with db.driver.session(database=db.database) as session:
            return session.execute_read(
                get_company_context,
                ticker,
                exchange,
                limit
            )
    finally:
        db.close()




