def get_company_events(tx,company_id:str):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:EXPERIENCED]->(e:FinancialEvent)
    RETURN e
    """

    result=tx.run(query,company_id=company_id)
    return [dict(record["e"]) for record in result]


def get_company_events_with_sources(tx, company_id: str):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:EXPERIENCED]->(e:FinancialEvent)
    OPTIONAL MATCH (e:FinancialEvent)-[:SUPPORTED_BY]->(s:Source)
    RETURN e,collect(s) as sources"""

    result=tx.run(query,company_id=company_id)
    return [
        {
            "event":dict(record["e"]),
            "sources":[dict(s) for s in record["sources"]]
        }
        for record in result
    ]

def get_related_companies(tx, company_id:str):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:BELONGS_TO]->(s:Sector)
    MATCH (other:Company)-[:BELONGS_TO]->(s:Sector)
    WHERE other.company_id<>c.company_id
    RETURN DISTINCT other"""
    result = tx.run(query, company_id=company_id)
    return [dict(record["other"]) for record in result]

def get_sector_events(tx, company_id:str):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:BELONGS_TO]->(s:Sector)
    MATCH (other:Company)-[:BELONGS_TO]->(s)
    WHERE other.company_id<>c.company_id
    MATCH (other)-[:EXPERIENCED]->(e:FinancialEvent)
    OPTIONAL MATCH (e)-[:SUPPORTED_BY]->(src:Source)
    RETURN other,e,collect(DISTINCT src) as sources"""

    result=tx.run(query,company_id=company_id)
    return [
        {
            "company": dict(record["other"]),
            "event": dict(record["e"]),
            "sources": [
                dict(src) for src in record["sources"]
            ]
        }
        for record in result
    ]

def get_verified_company_events(
    tx,
    company_id: str,
    min_confidence: float = 0.8,
    limit: int = 10
):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:EXPERIENCED]->(e:FinancialEvent)
    WHERE e.verification_status='VERIFIED' AND
    e.confidence>=$min_confidence
    RETURN e
    ORDER BY e.occurred_at DESC
    LIMIT $limit"""

    result=tx.run(query,company_id=company_id,min_confidence=min_confidence,limit=limit)
    return [dict(record["e"]) for record in result]

def get_recent_verified_events(
    tx,
    company_id: str,
    days: int = 7,
    min_confidence: float = 0.8,
    limit: int = 10
):
    query="""
    MATCH (c:Company {company_id:$company_id})
    -[:EXPERIENCED]->(e:FinancialEvent)
    WHERE e.verification_status='VERIFIED' AND
    e.confidence>=$min_confidence AND datetime(e.occurred_at)>=datetime()-duration({days:$days})
    RETURN e
    ORDER BY e.occurred_at DESC
    LIMIT $limit
    """
    result=tx.run(query,company_id=company_id,min_confidence=min_confidence,days=days,limit=limit)
    return [dict(record["e"]) for record in result]





