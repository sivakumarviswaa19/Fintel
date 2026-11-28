CREATE CONSTRAINT company_id_unique IF NOT EXISTS
FOR (c:Company)
REQUIRE c.company_id IS UNIQUE;

CREATE CONSTRAINT sector_id_unique IF NOT EXISTS
FOR (s:Sector)
REQUIRE s.sector_id IS UNIQUE;

CREATE CONSTRAINT financialEvent_id_unique IF NOT EXISTS
FOR (fe:FinancialEvent)
REQUIRE fe.event_id IS UNIQUE;

CREATE CONSTRAINT source_id_unique IF NOT EXISTS
FOR (s:Source)
REQUIRE s.source_id IS UNIQUE;