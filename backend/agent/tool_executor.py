from __future__ import annotations
import json
from loguru import logger

from backend.services.data_service import data_service
from backend.services.technical_service import technical_service
from backend.services.fundamental_service import fundamental_service


class ToolExecutor:
    async def execute(self, tool_name: str, arguments: dict) -> str:
        """执行工具调用，返回 JSON 字符串结果"""
        try:
            handler = getattr(self, f"_handle_{tool_name}", None)
            if not handler:
                return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
            result = await handler(arguments)
            return json.dumps(result, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"工具 {tool_name} 执行失败: {e}")
            return json.dumps({"error": f"执行失败: {str(e)}"}, ensure_ascii=False)

    async def _handle_get_stock_price(self, args: dict) -> dict:
        symbol = args["symbol"]
        realtime = args.get("realtime", False)

        if realtime:
            quote = await data_service.get_realtime_quote(symbol)
            return {
                "type": "realtime_quote",
                "data": quote.model_dump(),
            }

        period = args.get("period", "daily")
        start_date = args.get("start_date")
        end_date = args.get("end_date")

        klines = await data_service.get_history(symbol, period, start_date, end_date)
        code, name, _market = data_service.resolve_symbol(symbol)

        summary = {
            "latest_close": klines[-1].close if klines else None,
            "period_high": max(k.high for k in klines) if klines else None,
            "period_low": min(k.low for k in klines) if klines else None,
            "data_points": len(klines),
        }

        return {
            "type": "history",
            "symbol": code,
            "name": name,
            "period": period,
            "summary": summary,
            "price_data": [k.model_dump() for k in klines[-60:]],
        }

    async def _handle_calculate_technical_indicators(self, args: dict) -> dict:
        symbol = args["symbol"]
        indicators = args.get("indicators", ["macd", "kdj", "rsi"])
        period = args.get("period", "daily")

        code, name, _market = data_service.resolve_symbol(symbol)
        results = await technical_service.calculate_all(symbol, indicators, period)

        summary = {}
        for ind_name, ind_data in results.items():
            if "interpretation" in ind_data:
                summary[ind_name] = ind_data["interpretation"]

        return {
            "type": "technical_indicators",
            "symbol": code,
            "name": name,
            "indicators": results,
            "summary": summary,
        }

    async def _handle_get_fundamental_data(self, args: dict) -> dict:
        symbol = args["symbol"]
        metrics = args.get("metrics")
        code, name, _market = data_service.resolve_symbol(symbol)
        result = await fundamental_service.get_all(symbol, metrics)
        return {
            "type": "fundamental",
            "symbol": code,
            "name": name,
            "data": result,
        }

    async def _handle_scan_market(self, args: dict) -> dict:
        from backend.services.market_scanner import market_scanner
        condition = args["condition"]
        market = args.get("market", "a_share")
        results = await market_scanner.scan(condition, market)
        return {
            "type": "market_scan",
            "condition": condition,
            "results": results,
        }

    async def _handle_set_alert(self, args: dict) -> dict:
        from backend.services.alert_service import alert_service
        symbol = args["symbol"]
        alert_type = args["alert_type"]
        threshold = args.get("threshold")

        code, name, _market = data_service.resolve_symbol(symbol)
        alert_id = alert_service.add_alert(code, name, alert_type, threshold)
        return {
            "type": "alert_set",
            "alert_id": alert_id,
            "symbol": code,
            "name": name,
            "alert_type": alert_type,
            "threshold": threshold,
            "message": f"已为 {name}({code}) 设置 {alert_type} 告警",
        }

    async def _handle_analyze_kline_pattern(self, args: dict) -> dict:
        symbol = args["symbol"]
        lookback_days = args.get("lookback_days", 60)
        code, name, _market = data_service.resolve_symbol(symbol)

        df = await data_service.get_history_df(symbol)
        df = df.tail(lookback_days)

        patterns = self._detect_patterns(df)
        return {
            "type": "kline_pattern",
            "symbol": code,
            "name": name,
            "lookback_days": lookback_days,
            "patterns": patterns,
        }

    def _detect_patterns(self, df) -> list[dict]:
        """简单K线形态识别"""
        patterns = []
        if len(df) < 3:
            return patterns

        for i in range(-5, 0):
            if i >= -len(df):
                row = df.iloc[i]
                date_str = df.index[i].strftime("%Y-%m-%d")
                body = abs(row["close"] - row["open"])
                upper_shadow = row["high"] - max(row["close"], row["open"])
                lower_shadow = min(row["close"], row["open"]) - row["low"]
                total_range = row["high"] - row["low"]

                if total_range == 0:
                    continue

                if body / total_range < 0.1:
                    patterns.append({
                        "date": date_str,
                        "pattern": "十字星",
                        "description": "开盘价与收盘价几乎相同，表示多空力量平衡",
                        "signal": "反转信号（需结合位置判断）",
                    })
                elif lower_shadow > body * 2 and upper_shadow < body * 0.5:
                    patterns.append({
                        "date": date_str,
                        "pattern": "锤子线" if row["close"] > row["open"] else "上吊线",
                        "description": "长下影线，显示下方有支撑",
                        "signal": "底部看涨信号" if row["close"] > row["open"] else "顶部看跌信号",
                    })
                elif upper_shadow > body * 2 and lower_shadow < body * 0.5:
                    patterns.append({
                        "date": date_str,
                        "pattern": "射击之星",
                        "description": "长上影线，显示上方有压力",
                        "signal": "看跌信号",
                    })

        if len(df) >= 2:
            prev = df.iloc[-2]
            curr = df.iloc[-1]
            if prev["close"] < prev["open"] and curr["close"] > curr["open"]:
                if curr["close"] > prev["open"] and curr["open"] < prev["close"]:
                    patterns.append({
                        "date": df.index[-1].strftime("%Y-%m-%d"),
                        "pattern": "看涨吞没",
                        "description": "阳线完全包裹前一根阴线",
                        "signal": "强烈看涨反转信号",
                    })
            elif prev["close"] > prev["open"] and curr["close"] < curr["open"]:
                if curr["open"] > prev["close"] and curr["close"] < prev["open"]:
                    patterns.append({
                        "date": df.index[-1].strftime("%Y-%m-%d"),
                        "pattern": "看跌吞没",
                        "description": "阴线完全包裹前一根阳线",
                        "signal": "强烈看跌反转信号",
                    })

        if not patterns:
            patterns.append({
                "date": df.index[-1].strftime("%Y-%m-%d"),
                "pattern": "无明显形态",
                "description": "近期K线未出现经典形态",
                "signal": "观望",
            })

        return patterns


tool_executor = ToolExecutor()
