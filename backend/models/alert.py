from __future__ import annotations
from pydantic import BaseModel
from datetime import datetime
from enum import Enum


class AlertType(str, Enum):
    PRICE_ABOVE = "price_above"
    PRICE_BELOW = "price_below"
    VOLUME_SPIKE = "volume_spike"
    MACD_CROSS = "macd_cross"
    RSI_OVERBOUGHT = "rsi_overbought"
    RSI_OVERSOLD = "rsi_oversold"


class AlertRule(BaseModel):
    id: str | None = None
    symbol: str
    name: str = ""
    alert_type: AlertType
    threshold: float | None = None
    active: bool = True
    created_at: datetime | None = None


class AlertNotification(BaseModel):
    rule_id: str
    symbol: str
    name: str
    alert_type: AlertType
    message: str
    current_value: float
    threshold: float | None
    triggered_at: datetime
