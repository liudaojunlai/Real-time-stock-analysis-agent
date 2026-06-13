from __future__ import annotations
import pandas as pd
import ta as ta_lib
from loguru import logger

from config.constants import INDICATOR_DEFAULTS
from backend.services.data_service import data_service


class TechnicalService:
    async def calculate_macd(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        fast = INDICATOR_DEFAULTS["macd"]["fast"]
        slow = INDICATOR_DEFAULTS["macd"]["slow"]
        signal = INDICATOR_DEFAULTS["macd"]["signal"]

        macd_indicator = ta_lib.trend.MACD(df["close"], window_slow=slow, window_fast=fast, window_sign=signal)
        dates = df.index.strftime("%Y-%m-%d").tolist()

        macd_line = macd_indicator.macd()
        signal_line = macd_indicator.macd_signal()
        histogram = macd_indicator.macd_diff()

        return {
            "name": "MACD",
            "dates": dates,
            "macd": self._series_to_list(macd_line),
            "signal": self._series_to_list(signal_line),
            "histogram": self._series_to_list(histogram),
            "interpretation": self._interpret_macd(macd_line, signal_line),
        }

    async def calculate_kdj(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        k_period = INDICATOR_DEFAULTS["kdj"]["k_period"]
        d_period = INDICATOR_DEFAULTS["kdj"]["d_period"]

        stoch = ta_lib.momentum.StochasticOscillator(
            df["high"], df["low"], df["close"], window=k_period, smooth_window=d_period
        )
        dates = df.index.strftime("%Y-%m-%d").tolist()

        k_values = self._series_to_list(stoch.stoch())
        d_values = self._series_to_list(stoch.stoch_signal())
        j_values = [
            round(3 * k - 2 * d, 2) if k is not None and d is not None else None
            for k, d in zip(k_values, d_values)
        ]

        return {
            "name": "KDJ",
            "dates": dates,
            "k": k_values,
            "d": d_values,
            "j": j_values,
            "interpretation": self._interpret_kdj(k_values, d_values, j_values),
        }

    async def calculate_rsi(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        rsi_period = INDICATOR_DEFAULTS["rsi"]["period"]

        rsi = ta_lib.momentum.RSIIndicator(df["close"], window=rsi_period).rsi()
        dates = df.index.strftime("%Y-%m-%d").tolist()

        return {
            "name": "RSI",
            "dates": dates,
            "rsi": self._series_to_list(rsi),
            "interpretation": self._interpret_rsi(rsi),
        }

    async def calculate_bollinger(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        bb_period = INDICATOR_DEFAULTS["bollinger"]["period"]
        std_dev = INDICATOR_DEFAULTS["bollinger"]["std_dev"]

        bb = ta_lib.volatility.BollingerBands(df["close"], window=bb_period, window_dev=std_dev)
        dates = df.index.strftime("%Y-%m-%d").tolist()

        upper = bb.bollinger_hband()
        middle = bb.bollinger_mavg()
        lower = bb.bollinger_lband()

        return {
            "name": "布林带",
            "dates": dates,
            "upper": self._series_to_list(upper),
            "middle": self._series_to_list(middle),
            "lower": self._series_to_list(lower),
            "close": self._series_to_list(df["close"]),
            "interpretation": self._interpret_bollinger(df["close"], upper, lower),
        }

    async def calculate_ma(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        dates = df.index.strftime("%Y-%m-%d").tolist()
        periods = INDICATOR_DEFAULTS["ma_periods"]

        ma_data = {}
        for p in periods:
            if len(df) >= p:
                ma = ta_lib.trend.SMAIndicator(df["close"], window=p).sma_indicator()
                ma_data[f"MA{p}"] = self._series_to_list(ma)

        return {
            "name": "均线",
            "dates": dates,
            "ma_lines": ma_data,
            "close": self._series_to_list(df["close"]),
            "interpretation": self._interpret_ma(df["close"], ma_data),
        }

    async def calculate_volume_analysis(self, symbol: str, period: str = "daily") -> dict:
        df = await data_service.get_history_df(symbol, period)
        dates = df.index.strftime("%Y-%m-%d").tolist()

        vol_ma5 = ta_lib.trend.SMAIndicator(df["volume"], window=5).sma_indicator()
        vol_ma10 = ta_lib.trend.SMAIndicator(df["volume"], window=10).sma_indicator()

        latest_vol = df["volume"].iloc[-1]
        avg_vol_5 = vol_ma5.iloc[-1] if not pd.isna(vol_ma5.iloc[-1]) else 0
        vol_ratio = round(latest_vol / avg_vol_5, 2) if avg_vol_5 > 0 else 0

        return {
            "name": "成交量分析",
            "dates": dates,
            "volume": self._series_to_list(df["volume"]),
            "vol_ma5": self._series_to_list(vol_ma5),
            "vol_ma10": self._series_to_list(vol_ma10),
            "volume_ratio": vol_ratio,
            "interpretation": self._interpret_volume(vol_ratio, df),
        }

    async def calculate_all(self, symbol: str, indicators: list[str], period: str = "daily") -> dict:
        results = {}
        indicator_map = {
            "macd": self.calculate_macd,
            "kdj": self.calculate_kdj,
            "rsi": self.calculate_rsi,
            "bollinger": self.calculate_bollinger,
            "ma": self.calculate_ma,
            "volume": self.calculate_volume_analysis,
        }
        for ind in indicators:
            if ind in indicator_map:
                try:
                    results[ind] = await indicator_map[ind](symbol, period)
                except Exception as e:
                    logger.error(f"计算 {ind} 失败: {e}")
                    results[ind] = {"name": ind, "error": str(e)}
        return results

    def _series_to_list(self, series: pd.Series) -> list[float | None]:
        return [round(float(v), 4) if pd.notna(v) else None for v in series]

    def _interpret_macd(self, macd_line: pd.Series, signal_line: pd.Series) -> str:
        last_macd = macd_line.iloc[-1]
        last_signal = signal_line.iloc[-1]
        prev_macd = macd_line.iloc[-2]
        prev_signal = signal_line.iloc[-2]

        if pd.isna(last_macd) or pd.isna(last_signal):
            return "MACD数据不足"

        if prev_macd <= prev_signal and last_macd > last_signal:
            return "MACD金叉，短期看多信号"
        elif prev_macd >= prev_signal and last_macd < last_signal:
            return "MACD死叉，短期看空信号"
        elif last_macd > 0 and last_macd > last_signal:
            return "MACD在零轴上方且多头排列，趋势偏强"
        elif last_macd < 0 and last_macd < last_signal:
            return "MACD在零轴下方且空头排列，趋势偏弱"
        return "MACD信号不明确，观望为主"

    def _interpret_kdj(self, k: list, d: list, j: list) -> str:
        last_k = k[-1] if k[-1] is not None else 50
        last_j = j[-1] if j[-1] is not None else 50

        if last_j > 100:
            return "J值超买区域(>100)，注意回调风险"
        elif last_j < 0:
            return "J值超卖区域(<0)，可能存在反弹机会"
        elif last_k > 80:
            return "KDJ进入超买区域，短期可能面临调整"
        elif last_k < 20:
            return "KDJ进入超卖区域，短期可能迎来反弹"
        return "KDJ处于中性区域"

    def _interpret_rsi(self, rsi: pd.Series) -> str:
        last_rsi = rsi.iloc[-1]
        if pd.isna(last_rsi):
            return "RSI数据不足"
        if last_rsi > 80:
            return f"RSI={last_rsi:.1f}，严重超买，注意回调风险"
        elif last_rsi > 70:
            return f"RSI={last_rsi:.1f}，进入超买区域"
        elif last_rsi < 20:
            return f"RSI={last_rsi:.1f}，严重超卖，可能存在反弹机会"
        elif last_rsi < 30:
            return f"RSI={last_rsi:.1f}，进入超卖区域"
        return f"RSI={last_rsi:.1f}，处于正常区间"

    def _interpret_bollinger(self, close: pd.Series, upper: pd.Series, lower: pd.Series) -> str:
        last_close = close.iloc[-1]
        last_upper = upper.iloc[-1]
        last_lower = lower.iloc[-1]

        if pd.isna(last_upper):
            return "布林带数据不足"

        if last_close > last_upper:
            return "价格突破布林带上轨，短期偏强但注意超买"
        elif last_close < last_lower:
            return "价格跌破布林带下轨，短期偏弱但注意超卖反弹"
        elif last_close > (last_upper + last_lower) / 2:
            return "价格位于布林带中轨上方，趋势偏多"
        return "价格位于布林带中轨下方，趋势偏空"

    def _interpret_ma(self, close: pd.Series, ma_data: dict) -> str:
        last_close = close.iloc[-1]
        interpretations = []
        if "MA5" in ma_data and ma_data["MA5"][-1] is not None:
            if "MA10" in ma_data and ma_data["MA10"][-1] is not None:
                if ma_data["MA5"][-1] > ma_data["MA10"][-1]:
                    interpretations.append("短期均线多头排列")
                else:
                    interpretations.append("短期均线空头排列")
        if "MA20" in ma_data and ma_data["MA20"][-1] is not None:
            if last_close > ma_data["MA20"][-1]:
                interpretations.append("站上20日均线")
            else:
                interpretations.append("跌破20日均线")
        return "；".join(interpretations) if interpretations else "均线信号不明确"

    def _interpret_volume(self, vol_ratio: float, df: pd.DataFrame) -> str:
        if vol_ratio > 3:
            return f"量比{vol_ratio}，显著放量，关注突破方向"
        elif vol_ratio > 1.5:
            return f"量比{vol_ratio}，温和放量"
        elif vol_ratio < 0.5:
            return f"量比{vol_ratio}，明显缩量，市场观望情绪浓"
        return f"量比{vol_ratio}，成交量正常"


technical_service = TechnicalService()
