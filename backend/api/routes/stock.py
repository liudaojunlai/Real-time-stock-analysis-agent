from __future__ import annotations
from fastapi import APIRouter, Query
from backend.services.data_service import data_service
from backend.models.stock import StockInfo

router = APIRouter(prefix="/api/stock", tags=["stock"])


@router.get("/search")
async def search_stock(keyword: str = Query(..., description="搜索关键词")):
    results = await data_service.search_stock(keyword)
    return {"results": [r.model_dump() for r in results]}


@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    quote = await data_service.get_realtime_quote(symbol)
    return quote.model_dump()


@router.get("/history/{symbol}")
async def get_history(
    symbol: str,
    period: str = Query("daily", description="K线周期"),
    start_date: str | None = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str | None = Query(None, description="结束日期 YYYY-MM-DD"),
):
    klines = await data_service.get_history(symbol, period, start_date, end_date)
    return {"symbol": symbol, "period": period, "data": [k.model_dump() for k in klines]}
