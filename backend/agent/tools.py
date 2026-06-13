TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_stock_price",
            "description": "获取股票的实时报价或历史K线数据。可以查询最新价格、涨跌幅，也可以获取一段时间内的日K/周K数据。",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "股票代码或名称，如 '600519'、'贵州茅台'、'sh600519'"
                    },
                    "period": {
                        "type": "string",
                        "enum": ["daily", "weekly", "monthly"],
                        "description": "K线周期，默认 daily"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "起始日期 YYYY-MM-DD，默认最近半年"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYY-MM-DD，默认今天"
                    },
                    "realtime": {
                        "type": "boolean",
                        "description": "是否只获取实时报价，true则只返回最新价格信息"
                    }
                },
                "required": ["symbol"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_technical_indicators",
            "description": "计算股票的技术指标，包括MACD、KDJ、RSI、布林带、均线、成交量分析。返回指标数据和专业解读。",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "股票代码或名称"
                    },
                    "indicators": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["macd", "kdj", "rsi", "bollinger", "ma", "volume"]
                        },
                        "description": "要计算的指标列表"
                    },
                    "period": {
                        "type": "string",
                        "enum": ["daily", "weekly"],
                        "description": "K线周期，默认 daily"
                    }
                },
                "required": ["symbol", "indicators"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_fundamental_data",
            "description": "获取股票的基本面数据，包括PE/PB估值、财务报表、营收利润趋势、行业对比。",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "股票代码或名称"
                    },
                    "metrics": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["pe", "pb", "revenue", "profit", "financial_report", "industry_comparison"]
                        },
                        "description": "要查询的指标类型"
                    }
                },
                "required": ["symbol"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scan_market",
            "description": "扫描全市场寻找符合特定条件的股票，如放量突破、涨停板、均线金叉/死叉等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "condition": {
                        "type": "string",
                        "enum": ["volume_breakout", "price_breakout", "limit_up", "limit_down", "golden_cross", "death_cross"],
                        "description": "扫描条件：volume_breakout=放量突破, price_breakout=价格突破, limit_up=涨停, limit_down=跌停, golden_cross=金叉, death_cross=死叉"
                    },
                    "market": {
                        "type": "string",
                        "enum": ["a_share", "hk", "us"],
                        "description": "市场，默认 a_share"
                    }
                },
                "required": ["condition"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_alert",
            "description": "为股票设置价格或技术指标告警，当条件触发时会推送通知。",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "股票代码或名称"
                    },
                    "alert_type": {
                        "type": "string",
                        "enum": ["price_above", "price_below", "volume_spike", "macd_cross", "rsi_overbought", "rsi_oversold"],
                        "description": "告警类型"
                    },
                    "threshold": {
                        "type": "number",
                        "description": "触发阈值，如价格告警则为目标价格，量比告警则为量比倍数"
                    }
                },
                "required": ["symbol", "alert_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_kline_pattern",
            "description": "分析股票近期的K线形态，识别锤子线、十字星、吞没形态、头肩顶底等经典形态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "股票代码或名称"
                    },
                    "lookback_days": {
                        "type": "integer",
                        "description": "回溯天数，默认60天"
                    }
                },
                "required": ["symbol"]
            }
        }
    }
]
