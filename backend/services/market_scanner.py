from __future__ import annotations
import asyncio
import re
import json
import requests as req_lib
from loguru import logger

from backend.core.cache import cache_manager

SINA_HEADERS = {"Referer": "https://finance.sina.com.cn"}


class MarketScanner:
    async def scan(self, condition: str, market: str = "a_share") -> list:
        handler = getattr(self, f"_scan_{condition}", None)
        if not handler:
            return [{"error": f"不支持的扫描条件: {condition}"}]

        cache_key = f"scan:{condition}:{market}"
        cached = cache_manager.get(cache_key, "realtime")
        if cached:
            return cached

        try:
            results = await handler(market)
            cache_manager.set(cache_key, results, "realtime")
            return results
        except Exception as e:
            logger.error(f"市场扫描失败 {condition}: {e}")
            return [{"error": str(e)}]

    async def _get_market_data(self, node: str = "hs_a", sort: str = "changepercent", asc: int = 0, num: int = 20) -> list:
        """从新浪获取市场排行数据"""
        url = (
            f"https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
            f"Market_Center.getHQNodeDataSimple?page=1&num={num}&sort={sort}"
            f"&asc={asc}&node={node}&_s_r_a=page"
        )
        r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=15)
        if r.status_code == 200:
            return json.loads(r.text)
        return []

    async def _scan_limit_up(self, market: str) -> list:
        """涨停板"""
        data = await self._get_market_data(sort="changepercent", asc=0, num=50)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if pct >= 9.9:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                })
        return results[:20]

    async def _scan_limit_down(self, market: str) -> list:
        """跌停板"""
        data = await self._get_market_data(sort="changepercent", asc=1, num=50)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if pct <= -9.9:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                })
        return results[:20]

    async def _scan_volume_breakout(self, market: str) -> list:
        """放量上涨"""
        data = await self._get_market_data(sort="volume", asc=0, num=50)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if pct > 3:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                    "volume": float(item.get("volume", 0)),
                })
                if len(results) >= 15:
                    break
        return results

    async def _scan_price_breakout(self, market: str) -> list:
        """价格大涨（涨幅前列）"""
        data = await self._get_market_data(sort="changepercent", asc=0, num=20)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if pct > 5:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                })
        return results[:15]

    async def _scan_golden_cross(self, market: str) -> list:
        """温和上涨（可能金叉）"""
        data = await self._get_market_data(sort="changepercent", asc=0, num=50)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if 1 < pct < 5:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                    "note": "温和上涨，可能存在均线金叉",
                })
                if len(results) >= 15:
                    break
        return results

    async def _scan_death_cross(self, market: str) -> list:
        """大跌（可能死叉）"""
        data = await self._get_market_data(sort="changepercent", asc=1, num=20)
        results = []
        for item in data:
            pct = float(item.get("changepercent", 0))
            if pct < -3:
                results.append({
                    "symbol": item.get("symbol", "")[2:],
                    "name": item.get("name", ""),
                    "price": float(item.get("trade", 0)),
                    "change_pct": pct,
                    "note": "显著下跌，可能存在均线死叉",
                })
        return results[:15]


market_scanner = MarketScanner()
