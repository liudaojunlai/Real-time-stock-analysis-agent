MARKET_HOURS = {
    "a_share": {
        "morning": ("09:30", "11:30"),
        "afternoon": ("13:00", "15:00"),
        "timezone": "Asia/Shanghai",
    },
    "hk": {
        "morning": ("09:30", "12:00"),
        "afternoon": ("13:00", "16:00"),
        "timezone": "Asia/Hong_Kong",
    },
}

INDICATOR_DEFAULTS = {
    "ma_periods": [5, 10, 20, 60, 120, 250],
    "macd": {"fast": 12, "slow": 26, "signal": 9},
    "kdj": {"k_period": 9, "d_period": 3},
    "rsi": {"period": 14},
    "bollinger": {"period": 20, "std_dev": 2},
}
