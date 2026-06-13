from __future__ import annotations
from pydantic import BaseModel
from datetime import date, datetime


class StockQuote(BaseModel):
    symbol: str
    name: str
    price: float
    change: float
    change_pct: float
    volume: float
    amount: float
    high: float
    low: float
    open: float
    prev_close: float
    timestamp: datetime | None = None


class StockKline(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    amount: float | None = None


class StockInfo(BaseModel):
    symbol: str
    name: str
    market: str = "a_share"
