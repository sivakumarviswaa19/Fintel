from datetime import datetime,timezone
from uuid import uuid4
from database.Knowledge_Graph.connection import Neo4jConnection
from hashlib import sha256

from database.Knowledge_Graph.ontology import Company,Sector,FinancialEvent,VerificationStatus,Source,CompanyRelationship
from database.Knowledge_Graph.writer import create_company,create_financial_event,link_company_event,create_source,link_event_source,create_sector,link_company_sector,create_company_relationship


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

        accepted_statuses = ["supported", "partially_supported"]
        if any(status in accepted_statuses for status in statuses) \
                and "contradicted" not in statuses:
            verified_events.append(event)

    return verified_events

def store_company(tx, ticker, company_name, exchange):

    if not company_name or not company_name.strip():
        raise ValueError("Company name cannot be empty")

    if ticker:
        ticker = ticker.upper().strip()

        if exchange == "NSE" and ticker.endswith(".NS"):
            ticker = ticker[:-3]

        elif exchange == "BSE" and ticker.endswith(".BO"):
            ticker = ticker[:-3]

        company_id = f"{exchange}:{ticker}"

    else:
        normalized_name = company_name.strip().casefold()
        name_hash = sha256(normalized_name.encode()).hexdigest()[:16]
        company_id = f"COMPANY:{name_hash}"

    company = Company(
        company_id=company_id,
        name=company_name,
        ticker=ticker,
        exchange=exchange,
    )

    create_company(tx, company)

    return company.company_id


def store_sector(tx,sector_name):
    if not sector_name or not sector_name.strip():
        return None
    sector=Sector(
        sector_id=sector_name.lower().replace(" ","_"),
        name=sector_name,
    )
    create_sector(tx,sector)
    return sector.sector_id



def store_financial_event(tx,ticker,event,confidence=0.8):
    event_key=event["event_key"]
    unique_key=f"{ticker}:{event_key}"
    event_id=sha256(unique_key.encode()).hexdigest()
    summary = (
            event.get("summary")
            or event.get("description")
            or event["subject"]
    )

    event_date = event.get("event_date") or event.get("date")

    if isinstance(event_date, str):
        occurred_at = datetime.fromisoformat(event_date.replace("Z", "+00:00"))
    else:
        occurred_at = None
    financial_event = FinancialEvent(
        event_id=event_id,
        event_type=event["event_type"],
        title=event["subject"],
        summary=summary,
        occurred_at=occurred_at,
        discovered_at=datetime.now(timezone.utc),
        verification_status=VerificationStatus.VERIFIED,
        confidence=confidence
    )
    create_financial_event(tx,financial_event)
    return financial_event.event_id

def store_company_sector_relationship(tx,company_id,sector_id):
    link_company_sector(tx,company_id,sector_id)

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

def store_verified_events(tx,ticker,company_name,exchange,sector_name,research_output,verification_output):

    company_id=store_company(tx,ticker,company_name,exchange)
    sector_id=store_sector(tx,sector_name)
    if sector_id:
        store_company_sector_relationship(tx,company_id,sector_id)

    verified_events=get_verified_events(research_output,verification_output)
    if not verified_events:
        return []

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

def store_verified_relationships(tx,relationships):
    stored_relationships=[]
    for relationship in relationships:
        if relationship.get("verification_status")!="verified":
            continue
        source_id = store_company(tx,relationship["source_ticker"],relationship["source_name"],relationship["source_exchange"])

        target_id = store_company(tx,relationship["target_ticker"],relationship["target_name"],relationship["target_exchange"])

        relationship_obj = CompanyRelationship(
            source_company=source_id,
            target_company=target_id,
            relationship_type=relationship["relationship_type"],
            evidence=relationship["evidence"],
            source_url=str(relationship["source_url"]),
            verification_status=VerificationStatus.VERIFIED,
            confidence=relationship["confidence"],
            discovered_at=datetime.now(timezone.utc)
        )
        result=create_company_relationship(tx,relationship_obj)
        if result:
            stored_relationships.append(relationship_obj)
    return stored_relationships

def store_graph_data(tx,ticker,company_name,exchange,sector_name,research_output,verification_output,verified_relationships):
    stored_events=store_verified_events(tx,ticker,company_name,exchange,sector_name,research_output,verification_output)
    stored_relationships=store_verified_relationships(tx,verified_relationships)

    return {
        "stored_events": stored_events,
        "stored_relationships": stored_relationships
    }


def save_to_knowledge_graph(ticker,company_name,exchange,sector_name,research_output,verification_output,verified_relationships):

    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            stored_data=session.execute_write(
                store_graph_data,
                ticker,company_name,exchange,sector_name,research_output,verification_output,verified_relationships
            )
            return stored_data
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

def retrieve_company_context(ticker,exchange,limit=10):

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

def link_competitors(tx,company_a,company_b):
    query="""
    MATCH (a:Company {company_id:$company_a})
    MATCH (b:Company {company_id:$company_b})
    WHERE a.company_id<>b.company_id
    
    MERGE (a)-[r:COMPETES_WITH]->(b)
    RETURN r
    """

    return tx.run(query,company_a=company_a,company_b=company_b).single()

def link_suppliers(tx,supplier_id,company_id):

    query="""
    MATCH (supplier:Company {company_id:$supplier_id})
    MATCH (c:Company {company_id:$company_id})
    
    WHERE supplier.company_id<>c.company_id
    
    MERGE (supplier)-[r:SUPPLIES_TO]->(c)
    RETURN r
    """
    return tx.run(query,supplier_id=supplier_id,company_id=company_id).single()

def company_relationships(tx, company_id):

    query = """
    MATCH (c:Company {company_id: $company_id})
          -[r:COMPETES_WITH|SUPPLIES_TO]-
          (other:Company)

    WHERE r.verification_status = 'verified'

    RETURN
        other.company_id AS company_id,
        other.name AS name,
        other.ticker AS ticker,
        other.exchange AS exchange,

        type(r) AS relationship_type,

        startNode(r).company_id AS source_company,
        endNode(r).company_id AS target_company,

        r.evidence AS evidence,
        r.source_url AS source_url,
        r.confidence AS confidence,
        r.discovered_at AS discovered_at

    ORDER BY r.confidence DESC
    LIMIT 20
    """

    result = tx.run(query, company_id=company_id)

    return [record.data() for record in result]

def retrieve_company_relationships(company_id):

    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            return session.execute_read(
                company_relationships,
                company_id,
            )
    finally:
        db.close()












