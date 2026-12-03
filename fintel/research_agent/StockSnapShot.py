from pydantic import BaseModel,Field
from datetime import datetime,timezone


class MarketSnapshot(BaseModel):
    ticker: str
    exchange: str
    currency: str
    current_price: float
    previous_close: float | None=None
    change_percent: float | None=None
    price_timestamp: datetime | None = None
    validation_status: str="pending"
    validation_errors: list[str] = Field(default_factory=list)

class ValidationReport(BaseModel):
    valid:bool
    freshness_status:str
    errors:list[str]=Field(default_factory=list)


def create_market_snapshot(stock_info: dict) -> MarketSnapshot:

    market_time=stock_info.get("regularMarketTime")
    price_timestamp = (
        datetime.fromtimestamp(market_time, tz=timezone.utc)
        if isinstance(market_time, (int, float))
           and not isinstance(market_time, bool)
        else None
    )

    snapshot=MarketSnapshot(
        ticker=stock_info.get("symbol"),
        exchange=stock_info.get("exchange"),
        currency=stock_info.get("currency"),
        current_price=stock_info.get("currentPrice"),
        previous_close=stock_info.get("regularMarketPreviousClose"),
        change_percent=stock_info.get("regularMarketChangePercent"),
        price_timestamp=price_timestamp
    )
    return snapshot
