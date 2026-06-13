from __future__ import annotations
import asyncio
import pandas as pd
import akshare as ak
from loguru import logger

from backend.core.cache import cache_manager
from backend.services.data_service import data_service


class FundamentalService:
    async def get_valuation(self, symbol: str) -> dict:
        """获取估值数据 PE/PB"""
        code, name, _market = data_service.resolve_symbol(symbol)
        cache_key = f"valuation:{code}"
        cached = cache_manager.get(cache_key, "fundamental")
        if cached:
            return cached

        try:
            df = await asyncio.to_thread(ak.stock_zh_a_spot_em)
            row = df[df["代码"] == code]
            if row.empty:
                return {"symbol": code, "name": name, "error": "未找到估值数据"}
            row = row.iloc[0]
            result = {
                "symbol": code,
                "name": name,
                "pe_ttm": float(row["市盈率-动态"]) if pd.notna(row.get("市盈率-动态")) else None,
                "pb": float(row["市净率"]) if pd.notna(row.get("市净率")) else None,
                "total_market_cap": float(row["总市值"]) if pd.notna(row.get("总市值")) else None,
                "circulating_market_cap": float(row["流通市值"]) if pd.notna(row.get("流通市值")) else None,
            }
            cache_manager.set(cache_key, result, "fundamental")
            return result
        except Exception as e:
            logger.error(f"获取估值数据失败 {code}: {e}")
            return {"symbol": code, "name": name, "error": str(e)}

    async def get_financial_report(self, symbol: str) -> dict:
        """获取最近的财务报表摘要"""
        code, name, _market = data_service.resolve_symbol(symbol)
        cache_key = f"financial:{code}"
        cached = cache_manager.get(cache_key, "fundamental")
        if cached:
            return cached

        try:
            df = await asyncio.to_thread(ak.stock_financial_abstract_ths, symbol=code)
            if df is None or df.empty:
                return {"symbol": code, "name": name, "error": "未找到财务数据"}

            recent = df.head(4)
            reports = []
            for _, row in recent.iterrows():
                report = {}
                for col in df.columns:
                    val = row[col]
                    if pd.notna(val):
                        report[col] = str(val)
                reports.append(report)

            result = {
                "symbol": code,
                "name": name,
                "reports": reports,
            }
            cache_manager.set(cache_key, result, "fundamental")
            return result
        except Exception as e:
            logger.error(f"获取财报数据失败 {code}: {e}")
            return {"symbol": code, "name": name, "error": str(e)}

    async def get_profit_trend(self, symbol: str) -> dict:
        """获取营收利润趋势"""
        code, name, _market = data_service.resolve_symbol(symbol)
        cache_key = f"profit_trend:{code}"
        cached = cache_manager.get(cache_key, "fundamental")
        if cached:
            return cached

        try:
            df = await asyncio.to_thread(
                ak.stock_financial_analysis_indicator,
                symbol=code,
            )
            if df is None or df.empty:
                return {"symbol": code, "name": name, "error": "未找到利润趋势数据"}

            recent = df.head(8)
            result = {
                "symbol": code,
                "name": name,
                "periods": [],
            }
            for _, row in recent.iterrows():
                period_data = {}
                for col in df.columns:
                    val = row[col]
                    if pd.notna(val):
                        period_data[col] = str(val)
                result["periods"].append(period_data)

            cache_manager.set(cache_key, result, "fundamental")
            return result
        except Exception as e:
            logger.error(f"获取利润趋势失败 {code}: {e}")
            return {"symbol": code, "name": name, "error": str(e)}

    async def get_industry_comparison(self, symbol: str) -> dict:
        """获取行业对比数据"""
        code, name, _market = data_service.resolve_symbol(symbol)
        cache_key = f"industry:{code}"
        cached = cache_manager.get(cache_key, "fundamental")
        if cached:
            return cached

        try:
            df = await asyncio.to_thread(ak.stock_individual_info_em, symbol=code)
            industry = None
            if df is not None and not df.empty:
                ind_row = df[df["item"] == "行业"]
                if not ind_row.empty:
                    industry = str(ind_row.iloc[0]["value"])

            result = {
                "symbol": code,
                "name": name,
                "industry": industry,
            }

            if industry:
                try:
                    sector_df = await asyncio.to_thread(ak.stock_board_industry_cons_em, symbol=industry)
                    if sector_df is not None and not sector_df.empty:
                        peers = []
                        for _, row in sector_df.head(10).iterrows():
                            peer = {
                                "code": str(row.get("代码", "")),
                                "name": str(row.get("名称", "")),
                                "price": float(row["最新价"]) if pd.notna(row.get("最新价")) else None,
                                "change_pct": float(row["涨跌幅"]) if pd.notna(row.get("涨跌幅")) else None,
                            }
                            peers.append(peer)
                        result["peers"] = peers
                except Exception:
                    result["peers"] = []

            cache_manager.set(cache_key, result, "fundamental")
            return result
        except Exception as e:
            logger.error(f"获取行业对比失败 {code}: {e}")
            return {"symbol": code, "name": name, "error": str(e)}

    async def get_all(self, symbol: str, metrics: list[str] | None = None) -> dict:
        """获取全部基本面数据"""
        if not metrics:
            metrics = ["pe", "pb", "revenue", "profit", "financial_report", "industry_comparison"]

        results = {}
        if any(m in metrics for m in ["pe", "pb"]):
            results["valuation"] = await self.get_valuation(symbol)
        if "financial_report" in metrics:
            results["financial_report"] = await self.get_financial_report(symbol)
        if any(m in metrics for m in ["revenue", "profit"]):
            results["profit_trend"] = await self.get_profit_trend(symbol)
        if "industry_comparison" in metrics:
            results["industry"] = await self.get_industry_comparison(symbol)
        return results


fundamental_service = FundamentalService()
