from pydantic import BaseModel,Field,HttpUrl
from typing import Literal
from datetime import datetime
from enum import Enum

class Company(BaseModel):
    company_id:str
    name:str
    ticker:str | None=None
    exchange:str | None=None

class Sector(BaseModel):
    sector_id:str
    name:str

class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"
    UNVERIFIED = "UNVERIFIED"

class CompanyRelationship(BaseModel):
    source_company:str
    target_company:str

    relationship_type: Literal[
        "COMPETES_WITH",
        "SUPPLIES_TO"
    ]

    evidence: str
    source_url: HttpUrl
    verification_status: VerificationStatus
    confidence: float = Field(ge=0, le=1)
    discovered_at:datetime

class FinancialEvent(BaseModel):
    event_id:str
    event_type:str
    title:str
    summary:str
    occurred_at:datetime | None=None
    discovered_at:datetime
    verification_status:VerificationStatus
    confidence:float=Field(ge=0,le=1)

class Source(BaseModel):
    source_id:str
    url:HttpUrl
    title:str
    publisher:str
    published_at:datetime

class NodeType(str, Enum):
    COMPANY = "Company"
    SECTOR = "Sector"
    FINANCIAL_EVENT = "FinancialEvent"
    SOURCE = "Source"

class RelationshipType(str, Enum):
    BELONGS_TO = "BELONGS_TO"
    EXPERIENCED = "EXPERIENCED"
    SUPPORTED_BY = "SUPPORTED_BY"
    COMPETES_WITH = "COMPETES_WITH"
    SUPPLIES_TO = "SUPPLIES_TO"

ALLOWED_RELATIONSHIPS={
    RelationshipType.BELONGS_TO:(
        NodeType.COMPANY,
        NodeType.SECTOR
    ),
    RelationshipType.EXPERIENCED:(
        NodeType.COMPANY,
        NodeType.FINANCIAL_EVENT
    ),
    RelationshipType.SUPPORTED_BY:(
        NodeType.FINANCIAL_EVENT,
        NodeType.SOURCE
    ),
    RelationshipType.COMPETES_WITH: (
        NodeType.COMPANY,
        NodeType.COMPANY
    ),
    RelationshipType.SUPPLIES_TO: (
        NodeType.COMPANY,
        NodeType.COMPANY
    )
}

def validate_relationship(
    source_type: NodeType,
    relationship: RelationshipType,
    target_type: NodeType ):

    allowed=ALLOWED_RELATIONSHIPS.get(relationship)
    if allowed is None:
        return False

    source,target=allowed


    return (source_type==source and target==target_type)



