class StockAgentError(Exception):
    pass


class DataFetchError(StockAgentError):
    def __init__(self, symbol: str, reason: str):
        self.symbol = symbol
        self.reason = reason
        super().__init__(f"获取 {symbol} 数据失败: {reason}")


class SymbolNotFoundError(StockAgentError):
    def __init__(self, query: str):
        self.query = query
        super().__init__(f"未找到股票: {query}")


class AgentToolError(StockAgentError):
    def __init__(self, tool_name: str, reason: str):
        self.tool_name = tool_name
        self.reason = reason
        super().__init__(f"工具 {tool_name} 执行失败: {reason}")
