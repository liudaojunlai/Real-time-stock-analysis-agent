# Stock Agent - 实时股票分析 AI Agent

基于 DeepSeek 大模型的实时股票分析系统，支持 A股、美股、港股，通过自然语言对话获取专业分析。

## 功能

- **技术指标分析**：MACD、KDJ、RSI、布林带、均线、成交量分析
- **基本面分析**：PE/PB 估值、财务报表、行业对比
- **K线形态识别**：十字星、锤子线、吞没形态等
- **全市场扫描**：放量突破、涨停、跌停、均线金叉/死叉
- **实时预警**：价格突破、量比异动、指标超买超卖
- **多市场支持**：A股、美股（TSLA/AAPL/NVDA...）、港股（腾讯/美团/小米...）

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI + Python 3.11 |
| 大模型 | DeepSeek API (Function Calling) |
| 数据源 | 新浪财经实时接口 |
| 技术指标 | ta (Technical Analysis Library) |
| 前端 | Vue 3 + ECharts + TailwindCSS |
| 实时通信 | WebSocket |

## 快速启动

### 1. 配置

```bash
cd stock-agent
cp .env.example .env
# 编辑 .env，填入 DeepSeek API Key
```

### 2. 后端

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --port 8000
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev
```

### 4. 访问

- 前端界面：http://localhost:3000
- API 文档：http://localhost:8000/docs

## 使用示例

在对话面板中输入：

```
分析一下贵州茅台最近的走势
TSLA 的技术指标怎么样
帮我找出今天放量突破的股票
腾讯港股最近表现如何
给我设置一个茅台跌破1300的告警
```

## 项目结构

```
stock-agent/
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── agent/
│   │   ├── orchestrator.py     # Agent 主循环 (DeepSeek Function Calling)
│   │   ├── tools.py            # 6个工具定义
│   │   └── tool_executor.py    # 工具执行
│   ├── services/
│   │   ├── data_service.py     # 新浪数据接口 (A股/美股/港股)
│   │   ├── technical_service.py # 技术指标计算
│   │   ├── fundamental_service.py # 基本面分析
│   │   ├── alert_service.py    # 预警引擎
│   │   └── market_scanner.py   # 全市场扫描
│   └── api/routes/             # REST + WebSocket 接口
├── frontend/
│   └── src/components/
│       ├── StockChart.vue      # ECharts K线图
│       ├── ChatPanel.vue       # 对话面板
│       └── StockSelector.vue   # 股票搜索
├── config/                     # 配置
└── requirements.txt
```

## 架构

```
用户输入 → DeepSeek (Function Calling) → 工具调用 → 数据获取/计算 → 结果回传 → 综合分析
```

Agent 通过 ReAct 循环自动决定调用哪些工具，支持多轮工具调用后给出综合结论。

## 环境要求

- Python 3.11+
- Node.js 18+
- DeepSeek API Key
