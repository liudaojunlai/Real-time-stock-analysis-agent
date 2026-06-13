from __future__ import annotations
from pydantic import BaseModel


class IndicatorResult(BaseModel):
    name: str
    data: dict
    interpretation: str = ""


class MACDData(BaseModel):
    macd: list[float | None]
    signal: list[float | None]
    histogram: list[float | None]
    dates: list[str]


class KDJData(BaseModel):
    k: list[float | None]
    d: list[float | None]
    j: list[float | None]
    dates: list[str]


class RSIData(BaseModel):
    rsi: list[float | None]
    dates: list[str]


class BollingerData(BaseModel):
    upper: list[float | None]
    middle: list[float | None]
    lower: list[float | None]
    dates: list[str]


class MAData(BaseModel):
    periods: dict[str, list[float | None]]
    dates: list[str]
