from database.Knowledge_Graph.connection import Neo4jConnection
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


def get_company(tx,company_id):
    query="""
    MATCH (c:Company {company_id:$company_id})
    RETURN c
    """
    result=tx.run(query,company_id=company_id)
    record = result.single()
    return dict(record["c"]) if record else None

def retrieve_company(company_id:str):
    db=Neo4jConnection()

    try:
        with db.driver.session(database=db.database) as session:
            response=session.execute_read(
                get_company,
                company_id=company_id
            )
            return response
    finally:
        db.close()

def get_company_sector(tx,company_id):
    query = """
        MATCH (c:Company {company_id:$company_id})
        -[:BELONGS_TO]->(s:Sector)
        RETURN s
        """
    result = tx.run(query, company_id=company_id)
    record = result.single()
    return dict(record["s"]) if record else None

def retrieve_company_sector(company_id:str):
    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            response=session.execute_read(
                get_company_sector,
                company_id=company_id
            )
            return response
    finally:
        db.close()

def retrieve_relation_multiple_hop(tx,company_id):
    query="""
    MATCH path =
    (c:Company {company_id:$company_id})
    -[:SUPPLIES_TO|COMPETES_WITH*1..2]-
    (other:Company)

    RETURN path
    """

    result = tx.run(query, company_id=company_id)
    return [record["path"] for record in result]

def multiple_hop_relationship(company_id):
    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            response=session.execute_read(
                retrieve_relation_multiple_hop,
                company_id=company_id
            )
            return response
    finally:
        db.close()

def process_subgraph_paths(paths,primary_company=None):

    companies = {}
    relationships = {}
    if primary_company:
        companies[primary_company["company_id"]]=primary_company

    for path in paths:

        for node in path.nodes:
            company_id = node.get("company_id")

            if company_id:
                companies[company_id] = {
                    "company_id": company_id,
                    "ticker": node.get("ticker"),
                    "name": node.get("name"),
                    "exchange": node.get("exchange")
                }

        #get each relationship
        for relationship in path.relationships:

            source = relationship.start_node.get("company_id")
            target = relationship.end_node.get("company_id")
            relation_type = relationship.type

            relationship_key = (
                source,
                target,
                relation_type
            )

            if relationship_key not in relationships:
                relationships[relationship_key] = {
                    "source": source,
                    "target": target,
                    "type": relation_type
                }

    return {
        "companies": list(companies.values()),
        "relationships": list(relationships.values())
    }



