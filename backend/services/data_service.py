from __future__ import annotations
import asyncio
import re
from datetime import datetime, date
import pandas as pd
import requests as req_lib
from loguru import logger

from backend.core.cache import cache_manager
from backend.core.exceptions import DataFetchError, SymbolNotFoundError
from backend.models.stock import StockQuote, StockKline, StockInfo

SINA_HEADERS = {"Referer": "https://finance.sina.com.cn"}


class DataService:
    def __init__(self):
        self._stock_name_map: dict = {}
        self._stock_code_map: dict = {}

    async def init_stock_list(self):
        """启动时加载A股股票列表"""
        try:
            # 用新浪接口获取所有A股代码
            url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeDataSimple?page=1&num=5000&sort=symbol&asc=1&node=hs_a&_s_r_a=page"
            r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=30)
            if r.status_code == 200:
                import json
                data = json.loads(r.text)
                for item in data:
                    code = item.get("symbol", "")
                    name = item.get("name", "")
                    if code and name:
                        pure_code = code[2:] if code.startswith(("sh", "sz")) else code
                        self._stock_name_map[name] = pure_code
                        self._stock_code_map[pure_code] = name
                logger.info(f"加载 {len(self._stock_name_map)} 只A股映射")
            else:
                logger.warning("新浪A股列表接口返回非200，使用备用方案")
                await self._load_fallback_list()
        except Exception as e:
            logger.error(f"加载A股列表失败: {e}，使用备用方案")
            await self._load_fallback_list()

    async def _load_fallback_list(self):
        """备用：硬编码常见股票"""
        common_stocks = {
            "贵州茅台": "600519", "中国平安": "601318", "招商银行": "600036",
            "宁德时代": "300750", "比亚迪": "002594", "隆基绿能": "601012",
            "五粮液": "000858", "美的集团": "000333", "腾讯控股": "00700",
            "中国中免": "601888", "恒瑞医药": "600276", "药明康德": "603259",
            "工商银行": "601398", "建设银行": "601939", "中国银行": "601988",
            "农业银行": "601288", "浦发银行": "600000", "兴业银行": "601166",
            "格力电器": "000651", "海尔智家": "600690", "中兴通讯": "000063",
            "立讯精密": "002475", "迈瑞医疗": "300760", "海天味业": "603288",
        }
        for name, code in common_stocks.items():
            self._stock_name_map[name] = code
            self._stock_code_map[code] = name
        logger.info(f"加载 {len(common_stocks)} 只常见股票（备用）")

    def detect_market(self, query: str) -> str:
        """检测股票所属市场"""
        query = query.strip()
        upper = query.upper()

        # 美股标识
        us_tickers = {"TSLA", "AAPL", "GOOG", "GOOGL", "MSFT", "NVDA", "META",
                      "AMZN", "NFLX", "AMD", "INTC", "TSM", "BABA", "PDD", "JD",
                      "BIDU", "NTES", "BILI", "NIO", "XPEV", "LI", "COIN", "PLTR"}
        if upper in us_tickers:
            return "us"

        us_names = {"特斯拉", "苹果", "谷歌", "微软", "英伟达", "亚马逊", "奈飞",
                    "脸书", "台积电", "阿里巴巴美股", "拼多多美股", "英特尔", "AMD"}
        for name in us_names:
            if name in query:
                return "us"

        # 港股标识
        hk_names = {"腾讯", "美团", "小米", "快手", "哔哩哔哩港股", "阿里港股", "京东港股"}
        if query.isdigit() and len(query) == 5:
            return "hk"
        for name in hk_names:
            if name in query and "A股" not in query:
                return "hk"

        return "a_share"

    def resolve_symbol(self, query: str) -> tuple:
        """解析为 (代码, 名称, 市场)"""
        query = query.strip()
        market = self.detect_market(query)

        if market == "us":
            return self._resolve_us(query)
        elif market == "hk":
            return self._resolve_hk(query)
        else:
            return self._resolve_a_share(query)

    def _resolve_a_share(self, query: str) -> tuple:
        if query.startswith(("sh", "sz", "SH", "SZ")):
            query = query[2:]
        if query.isdigit() and len(query) == 6:
            name = self._stock_code_map.get(query, query)
            return query, name, "a_share"
        for name, code in self._stock_name_map.items():
            if query in name or name in query:
                return code, name, "a_share"
        # 尝试作为代码
        if query.isdigit():
            return query, query, "a_share"
        raise SymbolNotFoundError(query)

    def _resolve_us(self, query: str) -> tuple:
        us_map = {
            "特斯拉": "TSLA", "苹果": "AAPL", "谷歌": "GOOG", "微软": "MSFT",
            "英伟达": "NVDA", "亚马逊": "AMZN", "奈飞": "NFLX", "脸书": "META",
            "Meta": "META", "AMD": "AMD", "英特尔": "INTC", "台积电": "TSM",
            "阿里巴巴": "BABA", "拼多多": "PDD", "京东": "JD", "百度": "BIDU",
            "网易": "NTES", "哔哩哔哩": "BILI", "蔚来": "NIO", "小鹏": "XPEV",
            "理想": "LI",
        }
        for name, ticker in us_map.items():
            if query.upper() == ticker or name in query or query in name:
                return ticker, name, "us"
        return query.upper(), query.upper(), "us"

    def _resolve_hk(self, query: str) -> tuple:
        hk_map = {
            "腾讯": "00700", "美团": "03690", "小米": "01810", "快手": "01024",
            "阿里": "09988", "京东": "09618", "百度": "09888", "网易": "09999",
            "哔哩哔哩": "09626", "理想汽车": "02015", "小鹏汽车": "09868",
        }
        for name, code in hk_map.items():
            if query in name or name in query:
                return code, name, "hk"
        if query.isdigit() and len(query) == 5:
            return query, query, "hk"
        raise SymbolNotFoundError(query)

    def _get_sina_symbol(self, code: str, market: str) -> str:
        """转换为新浪接口格式"""
        if market == "us":
            return f"gb_{code.lower()}"
        elif market == "hk":
            return f"rt_hk{code}"
        else:
            if code.startswith("6") or code.startswith("5"):
                return f"sh{code}"
            else:
                return f"sz{code}"

    async def get_realtime_quote(self, symbol: str) -> StockQuote:
        """获取实时行情"""
        code, name, market = self.resolve_symbol(symbol)
        cache_key = f"quote:{market}:{code}"
        cached = cache_manager.get(cache_key, "realtime")
        if cached:
            return cached

        sina_symbol = self._get_sina_symbol(code, market)
        try:
            url = f"https://hq.sinajs.cn/list={sina_symbol}"
            r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=10)
            text = r.text

            if market == "us":
                quote = self._parse_us_quote(code, name, text)
            elif market == "hk":
                quote = self._parse_hk_quote(code, name, text)
            else:
                quote = self._parse_a_share_quote(code, name, text)

            cache_manager.set(cache_key, quote, "realtime")
            return quote
        except SymbolNotFoundError:
            raise
        except Exception as e:
            raise DataFetchError(code, str(e))

    def _parse_a_share_quote(self, code: str, name: str, text: str) -> StockQuote:
        """解析A股新浪行情数据"""
        match = re.search(r'"(.+)"', text)
        if not match or not match.group(1):
            raise DataFetchError(code, "无数据")
        parts = match.group(1).split(",")
        return StockQuote(
            symbol=code, name=parts[0] if parts[0] else name,
            price=float(parts[3]), open=float(parts[1]),
            prev_close=float(parts[2]), high=float(parts[4]),
            low=float(parts[5]), volume=float(parts[8]),
            amount=float(parts[9]),
            change=round(float(parts[3]) - float(parts[2]), 2),
            change_pct=round((float(parts[3]) - float(parts[2])) / float(parts[2]) * 100, 2) if float(parts[2]) > 0 else 0,
            timestamp=datetime.now(),
        )

    def _parse_us_quote(self, code: str, name: str, text: str) -> StockQuote:
        """解析美股新浪行情数据"""
        match = re.search(r'"(.+)"', text)
        if not match or not match.group(1):
            raise DataFetchError(code, "无数据")
        parts = match.group(1).split(",")
        # 新浪美股格式: 名称,最新价,涨跌幅,时间,涨跌额,今开,最高,最低,52周最高,52周最低,成交量...
        return StockQuote(
            symbol=code, name=parts[0] if parts[0] else name,
            price=float(parts[1]),
            change=float(parts[4]) if len(parts) > 4 else 0,
            change_pct=float(parts[2]) if len(parts) > 2 else 0,
            open=float(parts[5]) if len(parts) > 5 else 0,
            high=float(parts[6]) if len(parts) > 6 else 0,
            low=float(parts[7]) if len(parts) > 7 else 0,
            volume=float(parts[10]) if len(parts) > 10 else 0,
            amount=float(parts[11]) if len(parts) > 11 else 0,
            prev_close=round(float(parts[1]) - float(parts[4]), 2) if len(parts) > 4 else 0,
            timestamp=datetime.now(),
        )

    def _parse_hk_quote(self, code: str, name: str, text: str) -> StockQuote:
        """解析港股新浪行情数据"""
        match = re.search(r'"(.+)"', text)
        if not match or not match.group(1):
            raise DataFetchError(code, "无数据")
        parts = match.group(1).split(",")
        # 港股格式: 英文名,中文名,今开,昨收,最高,最低,最新价,涨跌额,涨跌幅,买入,卖出,成交额,成交量...
        return StockQuote(
            symbol=code, name=parts[1] if len(parts) > 1 and parts[1] else name,
            price=float(parts[6]) if len(parts) > 6 else 0,
            change=float(parts[7]) if len(parts) > 7 else 0,
            change_pct=float(parts[8]) if len(parts) > 8 else 0,
            open=float(parts[2]) if len(parts) > 2 else 0,
            prev_close=float(parts[3]) if len(parts) > 3 else 0,
            high=float(parts[4]) if len(parts) > 4 else 0,
            low=float(parts[5]) if len(parts) > 5 else 0,
            volume=float(parts[12]) if len(parts) > 12 else 0,
            amount=float(parts[11]) if len(parts) > 11 else 0,
            timestamp=datetime.now(),
        )

    async def get_history(
        self, symbol: str, period: str = "daily",
        start_date: str | None = None, end_date: str | None = None, adjust: str = "qfq",
    ) -> list:
        """获取历史K线（通过新浪接口）"""
        code, name, market = self.resolve_symbol(symbol)
        cache_key = f"history:{market}:{code}:{period}"
        cached = cache_manager.get(cache_key, "realtime")
        if cached:
            return cached

        try:
            if market == "us":
                klines = await self._get_us_history(code, period)
            elif market == "hk":
                klines = await self._get_hk_history(code, period)
            else:
                klines = await self._get_a_share_history(code, period)

            cache_manager.set(cache_key, klines, "realtime")
            return klines
        except Exception as e:
            raise DataFetchError(code, str(e))

    async def _get_a_share_history(self, code: str, period: str) -> list:
        """A股历史K线 - 新浪接口"""
        sina_code = f"sh{code}" if code.startswith("6") or code.startswith("5") else f"sz{code}"
        scale = {"daily": "240", "weekly": "1680", "monthly": "7200"}.get(period, "240")
        url = f"https://quotes.sina.cn/cn/api/jsonp_v2.php/var/CN_MarketDataService.getKLineData?symbol={sina_code}&scale={scale}&ma=no&datalen=250"
        r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=15)
        return self._parse_sina_kline(r.text)

    async def _get_us_history(self, code: str, period: str) -> list:
        """美股历史K线"""
        # 新浪美股K线接口
        url = f"https://stock.finance.sina.com.cn/usstock/api/jsonp_v2.php/var/US_MinKService.getDailyK?symbol={code.lower()}&type=daily&num=250"
        r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=15)
        return self._parse_sina_us_kline(r.text)

    async def _get_hk_history(self, code: str, period: str) -> list:
        """港股历史K线"""
        url = f"https://quotes.sina.cn/cn/api/jsonp_v2.php/var/CN_MarketDataService.getKLineData?symbol=rt_hk{code}&scale=240&ma=no&datalen=250"
        r = await asyncio.to_thread(req_lib.get, url, headers=SINA_HEADERS, timeout=15)
        return self._parse_sina_kline(r.text)

    def _parse_sina_kline(self, text: str) -> list:
        """解析新浪K线 JSON 数据"""
        import json
        match = re.search(r'\((\[.+\])\)', text)
        if not match:
            return []
        data = json.loads(match.group(1))
        klines = []
        for item in data:
            klines.append(StockKline(
                date=item.get("day", ""),
                open=float(item.get("open", 0)),
                close=float(item.get("close", 0)),
                high=float(item.get("high", 0)),
                low=float(item.get("low", 0)),
                volume=float(item.get("volume", 0)),
            ))
        return klines

    def _parse_sina_us_kline(self, text: str) -> list:
        """解析新浪美股K线"""
        import json
        match = re.search(r'\((\[.+\])\)', text)
        if not match:
            return []
        data = json.loads(match.group(1))
        klines = []
        for item in data:
            klines.append(StockKline(
                date=item.get("d", item.get("day", "")),
                open=float(item.get("o", item.get("open", 0))),
                close=float(item.get("c", item.get("close", 0))),
                high=float(item.get("h", item.get("high", 0))),
                low=float(item.get("l", item.get("low", 0))),
                volume=float(item.get("v", item.get("volume", 0))),
            ))
        return klines

    async def get_history_df(
        self, symbol: str, period: str = "daily",
        start_date: str | None = None, end_date: str | None = None,
    ) -> pd.DataFrame:
        """获取 DataFrame 格式历史数据（供技术指标使用）"""
        klines = await self.get_history(symbol, period, start_date, end_date)
        if not klines:
            code, _, _ = self.resolve_symbol(symbol)
            raise DataFetchError(code, "历史数据为空")

        data = [{"date": k.date, "open": k.open, "close": k.close,
                 "high": k.high, "low": k.low, "volume": k.volume} for k in klines]
        df = pd.DataFrame(data)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
        return df

    async def search_stock(self, keyword: str) -> list:
        """搜索股票"""
        results = []
        keyword_lower = keyword.lower()

        for name, code in self._stock_name_map.items():
            if keyword_lower in name.lower() or keyword_lower in code:
                results.append(StockInfo(symbol=code, name=name, market="a_share"))
                if len(results) >= 10:
                    break

        # 美股常见
        us_map = {"特斯拉": "TSLA", "苹果": "AAPL", "谷歌": "GOOG", "微软": "MSFT",
                  "英伟达": "NVDA", "亚马逊": "AMZN", "AMD": "AMD", "台积电": "TSM"}
        for name, ticker in us_map.items():
            if keyword_lower in name.lower() or keyword_lower in ticker.lower():
                results.append(StockInfo(symbol=ticker, name=name, market="us"))

        return results[:15]


data_service = DataService()
