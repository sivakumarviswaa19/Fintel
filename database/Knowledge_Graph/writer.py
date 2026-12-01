from database.Knowledge_Graph.connection import Neo4jConnection
from database.Knowledge_Graph.ontology import Company,Sector,FinancialEvent,Source,CompanyRelationship

def create_company(tx,company:Company):
    query="""
    MERGE (c:Company {company_id: $company_id})
    SET c.name=$name,
        c.ticker=$ticker,
        c.exchange=$exchange
    RETURN c
    """

    result=tx.run(
        query=query,
        company_id=company.company_id,
        ticker=company.ticker,
        exchange=company.exchange,
        name=company.name
    )
    return result.single()["c"]

def create_sector(tx,sector:Sector):

    query="""
    MERGE (s:Sector {sector_id:$sector_id})
    SET s.name=$name
    RETURN s"""

    result=tx.run(query=query,name=sector.name,sector_id=sector.sector_id)
    return result.single()["s"]

def create_financial_event(tx,financial_event:FinancialEvent):
    query="""
    MERGE (e:FinancialEvent {event_id:$event_id})
    SET e.event_type=$type,
        e.title=$title,
        e.summary=$summary,
        e.occurred_at=$occurred_at,
        e.discovered_at=$discovered_at,
        e.verification_status=$verification_status,
        e.confidence=$confidence
    RETURN e"""

    result=tx.run(
        query=query,
        event_id=financial_event.event_id,
        type=financial_event.event_type,
        title=financial_event.title,
        summary=financial_event.summary,
        occurred_at=financial_event.occurred_at,
        discovered_at=financial_event.discovered_at,
        verification_status=financial_event.verification_status.value,
        confidence=financial_event.confidence
    )
    return result.single()["e"]

def create_source(tx,source:Source):
    query="""
    MERGE (s:Source {source_id:$source_id})
    SET s.url=$url,
    s.title=$title,
    s.publisher=$publisher,
    s.published_at=$published_at
    RETURN s
    """

    result=tx.run(
        query=query,
        source_id=source.source_id,
        url=str(source.url),
        title=source.title,
        publisher=source.publisher,
        published_at=source.published_at
    )
    return result.single()["s"]

def link_company_sector(tx,company_id,sector_id):
    query="""
    MATCH (c:Company {company_id: $company_id})
    MATCH (s:Sector {sector_id: $sector_id})
    MERGE (c)-[:BELONGS_TO]->(s)
    RETURN c,s"""

    result=tx.run(query=query,company_id=company_id,sector_id=sector_id)
    return result.single()

def link_company_event(tx,company_id,event_id):
    query="""
    MATCH (c:Company {company_id: $company_id})
    MATCH (e:FinancialEvent {event_id: $event_id})
    MERGE (c)-[:EXPERIENCED]->(e)
    RETURN c,e"""
    result=tx.run(query=query,company_id=company_id,event_id=event_id)
    return result.single()

def link_event_source(tx,source_id,event_id):
    query="""
    MATCH(s:Source {source_id: $source_id})
    MATCH (e:FinancialEvent {event_id: $event_id})
    MERGE (e)-[:SUPPORTED_BY]->(s)
    RETURN e,s"""
    result=tx.run(query=query,source_id=source_id,event_id=event_id)
    return result.single()

def create_company_relationship(tx,relationship:CompanyRelationship):

    if relationship.relationship_type not in {"COMPETES_WITH","SUPPLIES_TO"}:
        raise ValueError("Invalid company relationship type")

    query=f"""
    MATCH (c:Company {{company_id: $source_company}})
    MATCH (other:Company {{company_id: $target_company}})
    
    MERGE (c)-[r:{relationship.relationship_type}]->(other)
    
    SET r.evidence=$evidence,
    r.source_url=$source_url,
    r.verification_status=$verification_status,
    r.confidence=$confidence,
    r.discovered_at=$discovered_at
    RETURN r
    """
    result=tx.run(
        query=query,
        source_company=relationship.source_company,
        target_company=relationship.target_company,
        evidence=relationship.evidence,
        source_url=str(relationship.source_url),
        verification_status=relationship.verification_status.value,
        confidence=relationship.confidence,
        discovered_at=relationship.discovered_at
    )
    return result.single()



