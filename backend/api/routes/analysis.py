from fastapi import APIRouter, Query
from backend.services.technical_service import technical_service

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/technical/{symbol}")
async def get_technical_indicators(
    symbol: str,
    indicators: str = Query("macd,kdj,rsi", description="逗号分隔的指标列表"),
    period: str = Query("daily"),
):
    ind_list = [i.strip() for i in indicators.split(",")]
    result = await technical_service.calculate_all(symbol, ind_list, period)
    return {"symbol": symbol, "indicators": result}
