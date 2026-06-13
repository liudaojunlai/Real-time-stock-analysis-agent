# Stock Agent - 完整构建过程

## 一、项目总览

基于 DeepSeek 大模型 Function Calling 的实时股票分析 Agent，支持 A股/美股/港股，通过自然语言对话获取专业分析。

```
架构流程:
用户输入 → DeepSeek (Function Calling) → 工具调用 → 新浪数据接口 → 技术指标计算 → 综合分析回复
           ↕ WebSocket 实时行情推送
```

---

## 二、目录结构

```
stock-agent/
├── .env                          # 环境变量（DeepSeek API Key）
├── requirements.txt              # Python 依赖
├── config/
│   ├── __init__.py
│   ├── settings.py               # Pydantic Settings 配置
│   └── constants.py              # 市场常量、指标参数
├── backend/
│   ├── __init__.py
│   ├── main.py                   # FastAPI 入口 + 生命周期管理
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # Agent 主循环（DeepSeek Function Calling）
│   │   ├── tools.py              # 6个工具定义 Schema
│   │   ├── tool_executor.py      # 工具执行分发 + K线形态识别
│   │   └── prompts.py            # 系统提示词
│   ├── api/routes/
│   │   ├── __init__.py
│   │   ├── stock.py              # 股票搜索/报价/历史 REST API
│   │   ├── analysis.py           # 技术指标分析 API
│   │   ├── chat.py               # Agent 对话 API（非流式）
│   │   ├── alert.py              # 预警 CRUD API
│   │   └── websocket.py          # WebSocket 端点 + 实时行情推送
│   ├── services/
│   │   ├── __init__.py
│   │   ├── data_service.py       # 新浪数据接口（A股/美股/港股）
│   │   ├── technical_service.py  # 技术指标计算（ta 库）
│   │   ├── fundamental_service.py # 基本面分析（AKShare）
│   │   ├── alert_service.py      # 预警引擎
│   │   └── market_scanner.py     # 全市场扫描
│   ├── models/
│   │   ├── __init__.py
│   │   ├── stock.py              # StockQuote/StockKline/StockInfo 模型
│   │   └── alert.py              # AlertRule/AlertNotification 模型
│   └── core/
│       ├── __init__.py
│       ├── cache.py              # TTL 缓存管理
│       ├── exceptions.py         # 自定义异常
│       └── scheduler.py          # APScheduler 定时任务
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js            # Vite 配置 + API 代理
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── src/
│       ├── main.js               # Vue 3 入口
│       ├── App.vue               # 主布局 + 实时价格显示
│       ├── styles/main.css       # TailwindCSS + 自定义样式
│       ├── services/api.js       # Axios API 封装
│       ├── composables/
│       │   ├── useWebSocket.js   # WebSocket 连接管理 + 实时行情
│       │   └── useChat.js        # 对话状态管理
│       └── components/
│           ├── StockChart.vue    # ECharts K线图 + 均线 + 成交量
│           ├── ChatPanel.vue     # 对话面板 + Markdown渲染
│           ├── StockSelector.vue # 股票搜索下拉
│           ├── FundamentalCard.vue # 基本面卡片
│           └── AlertPanel.vue    # 预警面板
└── tests/
    └── __init__.py
```

---

## 三、环境准备

### 3.1 系统要求
- Python 3.11+（建议 Homebrew 安装：`brew install python@3.11`）
- Node.js 18+
- DeepSeek API Key

### 3.2 创建 .env 文件
```bash
cd stock-agent
cat > .env << 'EOF'
DEEPSEEK_API_KEY=sk-your-deepseek-api-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
EOF
```

---

## 四、后端构建过程

### 4.1 创建 Python 虚拟环境
```bash
cd stock-agent
python3.11 -m venv .venv
source .venv/bin/activate
```

### 4.2 安装依赖
```bash
pip install -r requirements.txt
```

**requirements.txt 内容：**
```
# Core
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.3
pydantic-settings==2.7.1
python-dotenv==1.0.1

# Data
akshare>=1.14.0
pandas>=2.2.0
numpy>=1.26.0

# Technical Analysis
ta>=0.11.0

# LLM
openai>=1.58.0

# Async & Scheduling
httpx>=0.27.0
apscheduler>=3.10.4

# Caching
cachetools>=5.5.0

# Utilities
loguru>=0.7.3
orjson>=3.10.0
```

### 4.3 后端代码构建

#### Step 1: 配置层 (`config/`)

**config/settings.py** - Pydantic Settings 管理所有环境变量：
```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    cache_ttl_realtime: int = 30
    cache_ttl_after_hours: int = 3600
    cache_ttl_fundamental: int = 21600
    alert_check_interval: int = 30
    max_tool_rounds: int = 5
    tool_timeout: int = 30

    class Config:
        env_file = ".env"

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**config/constants.py** - 技术指标默认参数：
```python
MARKET_HOURS = {
    "a_share": {"morning": ("09:30", "11:30"), "afternoon": ("13:00", "15:00"), "timezone": "Asia/Shanghai"},
    "hk": {"morning": ("09:30", "12:00"), "afternoon": ("13:00", "16:00"), "timezone": "Asia/Hong_Kong"},
}

INDICATOR_DEFAULTS = {
    "ma_periods": [5, 10, 20, 60, 120, 250],
    "macd": {"fast": 12, "slow": 26, "signal": 9},
    "kdj": {"k_period": 9, "d_period": 3},
    "rsi": {"period": 14},
    "bollinger": {"period": 20, "std_dev": 2},
}
```

#### Step 2: 数据模型层 (`backend/models/`)

**backend/models/stock.py** - 股票数据模型：
```python
from pydantic import BaseModel
from datetime import datetime

class StockQuote(BaseModel):
    symbol: str
    name: str
    price: float
    change: float
    change_pct: float
    volume: float
    amount: float
    high: float
    low: float
    open: float
    prev_close: float
    timestamp: datetime | None = None

class StockKline(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    amount: float | None = None

class StockInfo(BaseModel):
    symbol: str
    name: str
    market: str = "a_share"
```

**backend/models/alert.py** - 预警模型：
```python
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class AlertType(str, Enum):
    PRICE_ABOVE = "price_above"
    PRICE_BELOW = "price_below"
    VOLUME_SPIKE = "volume_spike"
    MACD_CROSS = "macd_cross"
    RSI_OVERBOUGHT = "rsi_overbought"
    RSI_OVERSOLD = "rsi_oversold"

class AlertRule(BaseModel):
    id: str | None = None
    symbol: str
    name: str = ""
    alert_type: AlertType
    threshold: float | None = None
    active: bool = True
    created_at: datetime | None = None

class AlertNotification(BaseModel):
    rule_id: str
    symbol: str
    name: str
    alert_type: AlertType
    message: str
    current_value: float
    threshold: float | None
    triggered_at: datetime
```

#### Step 3: 核心基础设施 (`backend/core/`)

**backend/core/cache.py** - TTL 缓存（实时30s，基本面6h）：
```python
from cachetools import TTLCache
from config.settings import get_settings

class CacheManager:
    def __init__(self):
        settings = get_settings()
        self._realtime_cache = TTLCache(maxsize=1024, ttl=settings.cache_ttl_realtime)
        self._fundamental_cache = TTLCache(maxsize=256, ttl=settings.cache_ttl_fundamental)
        self._general_cache = TTLCache(maxsize=512, ttl=300)

    def get(self, key, cache_type="realtime"):
        return self._get_cache(cache_type).get(key)

    def set(self, key, value, cache_type="realtime"):
        self._get_cache(cache_type)[key] = value

    def _get_cache(self, cache_type):
        if cache_type == "fundamental": return self._fundamental_cache
        elif cache_type == "general": return self._general_cache
        return self._realtime_cache

cache_manager = CacheManager()
```

**backend/core/exceptions.py** - 自定义异常：
```python
class StockAgentError(Exception): pass

class DataFetchError(StockAgentError):
    def __init__(self, symbol, reason):
        super().__init__(f"获取 {symbol} 数据失败: {reason}")

class SymbolNotFoundError(StockAgentError):
    def __init__(self, query):
        super().__init__(f"未找到股票: {query}")
```

**backend/core/scheduler.py** - APScheduler 定时任务：
```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()

def setup_scheduler():
    # 预警检查：每30秒
    scheduler.add_job(alert_service.check_alerts, "interval", seconds=30, id="check_alerts")
    # 实时行情推送：每5秒
    scheduler.add_job(push_realtime_quotes, "interval", seconds=5, id="push_quotes")
    scheduler.start()
```

#### Step 4: 数据服务层 (`backend/services/`)

**backend/services/data_service.py** - 核心数据层（新浪财经API）：

关键设计：
- `detect_market(query)` - 自动识别 A股/美股/港股
- `resolve_symbol(query)` - 支持名称、代码、拼音多种输入格式
- `get_realtime_quote(symbol)` - 实时行情（hq.sinajs.cn）
- `get_history(symbol)` - 历史K线（quotes.sina.cn）
- `get_history_df(symbol)` - 返回 pandas DataFrame（供技术指标计算）
- `search_stock(keyword)` - 股票搜索
- 启动时通过 `init_stock_list()` 加载 5000+ A股映射

**backend/services/technical_service.py** - 技术指标计算（ta库）：
- MACD (趋势): `ta.trend.MACD`
- KDJ (动量): `ta.momentum.StochasticOscillator`
- RSI (动量): `ta.momentum.RSIIndicator`
- 布林带 (波动率): `ta.volatility.BollingerBands`
- 均线 (趋势): `ta.trend.SMAIndicator`
- 成交量分析: 量比计算

每个指标都有 `_interpret_xxx()` 方法生成中文解读。

**backend/services/market_scanner.py** - 全市场扫描（新浪排行API）：
- 涨停板 / 跌停板
- 放量突破
- 价格突破
- 均线金叉 / 死叉

**backend/services/fundamental_service.py** - 基本面分析（AKShare）：
- PE/PB 估值
- 财务报表摘要
- 营收利润趋势
- 行业对比

**backend/services/alert_service.py** - 预警引擎：
- 价格突破/跌破告警
- 量比异动告警
- MACD交叉/RSI超买超卖告警
- 触发时通过 WebSocket 推送通知

#### Step 5: Agent 核心 (`backend/agent/`)

**backend/agent/tools.py** - 6个工具定义（OpenAI Function Calling 格式）：

| 工具 | 功能 |
|---|---|
| `get_stock_price` | 实时/历史价格 |
| `calculate_technical_indicators` | MACD/KDJ/RSI/布林带/均线/成交量 |
| `get_fundamental_data` | PE/PB/财报/行业对比 |
| `scan_market` | 全市场条件扫描 |
| `set_alert` | 设置价格/指标告警 |
| `analyze_kline_pattern` | K线形态识别 |

**backend/agent/orchestrator.py** - Agent 主循环：
```python
# 核心逻辑
client = AsyncOpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")

async def run_stream(user_message, history):
    messages = [system_prompt] + history + [user_msg]
    while rounds < max_rounds:  # 最多5轮工具调用
        response = await client.chat.completions.create(
            model="deepseek-chat", messages=messages,
            tools=TOOLS, tool_choice="auto", stream=True
        )
        # 收集流式响应
        if no tool_calls: break
        # 执行工具，结果喂回
    return final_analysis + chart_data
```

**backend/agent/tool_executor.py** - 工具执行分发：
- 根据 tool_name 路由到对应 service
- 返回结构化 JSON 结果
- 内置 K线形态检测（十字星、锤子线、吞没形态等）

#### Step 6: API 路由层 (`backend/api/routes/`)

| 路由 | 方法 | 功能 |
|---|---|---|
| `/api/stock/search` | GET | 股票搜索 |
| `/api/stock/quote/{symbol}` | GET | 实时报价 |
| `/api/stock/history/{symbol}` | GET | 历史K线 |
| `/api/analysis/technical/{symbol}` | GET | 技术指标 |
| `/api/chat/` | POST | Agent 对话 |
| `/api/alert/` | GET/POST/DELETE | 预警管理 |
| `/ws/chat` | WebSocket | 实时通信 |

**WebSocket 协议消息类型：**
```
客户端 → 服务端:
  { type: "chat", message: "...", history: [...] }
  { type: "watch", symbol: "600519" }
  { type: "unwatch", symbol: "600519" }
  { type: "ping" }

服务端 → 客户端:
  { type: "content_chunk", content: "..." }  // 流式文本
  { type: "tool_call", tool: "...", args: "..." }  // 工具调用通知
  { type: "tool_result", tool: "...", result_preview: "..." }
  { type: "done", chart_data: {...} }
  { type: "price_update", data: { symbol, name, price, change, change_pct, ... } }
  { type: "alert", data: {...} }
  { type: "pong" }
```

#### Step 7: 应用入口 (`backend/main.py`)

```python
@asynccontextmanager
async def lifespan(app):
    await data_service.init_stock_list()    # 加载A股列表
    alert_service.set_ws_callback(broadcast_alert)  # 注册告警回调
    setup_scheduler()                        # 启动定时任务
    yield
    shutdown_scheduler()

app = FastAPI(title="股票分析 Agent", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], ...)
# 注册所有路由
```

### 4.4 启动后端
```bash
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

---

## 五、前端构建过程

### 5.1 初始化项目
```bash
cd stock-agent/frontend
npm install
```

**package.json 依赖：**
```json
{
  "dependencies": {
    "vue": "^3.4.0",
    "echarts": "^5.5.0",
    "vue-echarts": "^7.0.0",
    "axios": "^1.7.0",
    "marked": "^12.0.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "vite": "^5.4.0",
    "tailwindcss": "^3.4.0",
    "postcss": "^8.4.0",
    "autoprefixer": "^10.4.0"
  }
}
```

### 5.2 构建配置

**vite.config.js** - API 代理配置：
```javascript
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
      '/ws': { target: 'ws://localhost:8000', ws: true },
    },
  },
})
```

**tailwind.config.js** - TailwindCSS 配置：
```javascript
export default {
  content: ['./index.html', './src/**/*.{vue,js}'],
  theme: { extend: {} },
  plugins: [],
}
```

### 5.3 前端代码构建

#### 入口文件

**index.html**:
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <title>股票分析 Agent</title>
</head>
<body class="bg-gray-900 text-white">
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

**src/main.js**:
```javascript
import { createApp } from 'vue'
import App from './App.vue'
import './styles/main.css'
createApp(App).mount('#app')
```

#### 主布局 (App.vue)

```
┌────────────────────────────────────────────────────────┐
│ [Stock Agent] [搜索框] | [实时价格 LIVE] [时间] [连接状态] │
├──────────────────────────────────┬─────────────────────┤
│  K线图 (ECharts)                 │  AI 分析师对话面板   │
│  - 蜡烛图 + 成交量               │  - 消息历史          │
│  - MA5/MA10/MA20/MA60            │  - Markdown 渲染    │
│                                  │  - 快捷问题按钮      │
├──────────────────────────────────┤  - 输入框 + 发送    │
│  指标切换: [均线][MACD][KDJ]...  │                     │
├──────────────────────────────────┤                     │
│  基本面卡片: PE|PB|市值|行业     │                     │
└──────────────────────────────────┴─────────────────────┘
```

#### 核心组件

**StockChart.vue** - ECharts K线图：
- 蜡烛图（红涨绿跌，A股规则）
- 成交量柱状图
- MA 均线叠加（MA5/10/20/60）
- DataZoom 缩放滑块
- 十字光标 Tooltip
- 暗色主题

**ChatPanel.vue** - 对话面板：
- 用户/AI 消息气泡
- Markdown 渲染（marked 库）
- 快捷问题按钮
- 加载中动画
- 自动滚动到底部

**StockSelector.vue** - 股票搜索：
- 输入防抖 300ms
- 下拉搜索结果
- 点击选中后加载图表

**FundamentalCard.vue** - 基本面卡片：
- PE/PB 色彩编码（低估绿/高估红）
- 市值格式化（万亿/亿）
- 行业标签

#### Composables（状态管理）

**useWebSocket.js** - WebSocket 管理：
```javascript
// 功能：
// 1. 自动连接 ws://host/ws/chat
// 2. 断线自动重连（3秒）
// 3. 心跳保活（30秒 ping）
// 4. 实时行情接收（price_update）
// 5. watchSymbol() / unwatchSymbol() 订阅/取消

// 暴露:
// connected, latestQuotes, watchSymbol, unwatchSymbol, send
```

**useChat.js** - 对话状态：
```javascript
// 功能：
// 1. 维护聊天历史
// 2. 调用 /api/chat/ 发送消息
// 3. 管理加载状态
// 4. 提取图表数据

// 暴露:
// chatHistory, isLoading, currentChartData, sendMessage, clearHistory
```

**services/api.js** - Axios API 封装：
- `searchStock(keyword)` - 股票搜索
- `getQuote(symbol)` - 实时报价
- `getHistory(symbol)` - 历史K线
- `getTechnicalIndicators(symbol)` - 技术指标
- `sendChat(message, history)` - Agent 对话
- `getAlerts()` / `createAlert()` / `deleteAlert()` - 预警管理

### 5.4 启动前端
```bash
cd frontend
npm run dev
```

---

## 六、完整启动流程

```bash
# Terminal 1: 后端
cd stock-agent
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Terminal 2: 前端
cd stock-agent/frontend
npm run dev
```

- 前端界面：http://localhost:3000
- API 文档：http://localhost:8000/docs
- WebSocket：ws://localhost:3000/ws/chat（通过 Vite 代理到 8000）

---

## 七、核心技术实现细节

### 7.1 多市场支持

通过 `detect_market()` 自动识别：
- **A股**：6位纯数字（600519）、中文名（贵州茅台）、带前缀（sh600519）
- **美股**：大写字母（TSLA/AAPL/NVDA）、中文名（特斯拉/苹果/英伟达）
- **港股**：5位数字（00700）、中文名（腾讯/美团/小米）

### 7.2 新浪数据接口

| 功能 | 接口 |
|---|---|
| A股实时 | `hq.sinajs.cn/list=sh600519` |
| 美股实时 | `hq.sinajs.cn/list=gb_tsla` |
| 港股实时 | `hq.sinajs.cn/list=rt_hk00700` |
| A股K线 | `quotes.sina.cn/cn/api/jsonp_v2.php/.../getKLineData` |
| 美股K线 | `stock.finance.sina.com.cn/usstock/api/jsonp_v2.php/.../getDailyK` |
| 市场排行 | `vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeDataSimple` |

### 7.3 Agent ReAct 循环

```
用户: "分析贵州茅台走势"
  ↓
DeepSeek 决定调用: get_stock_price("贵州茅台")
  ↓
返回K线数据 → DeepSeek 决定继续: calculate_technical_indicators("600519", ["macd","kdj","rsi"])
  ↓
返回指标数据 → DeepSeek 生成综合分析文本
  ↓
最终输出: 分析文本 + 图表数据（前端渲染）
```

最多 5 轮工具调用，防止无限循环。

### 7.4 实时行情推送

```
用户选择股票 → 前端发送 { type: "watch", symbol: "600519" }
  ↓
服务端 ConnectionManager 记录订阅关系
  ↓
APScheduler 每5秒执行 push_realtime_quotes():
  - 收集所有连接的 watched_symbols
  - 逐个从新浪获取最新价
  - 广播 { type: "price_update", data: {...} }
  ↓
前端 useWebSocket 接收更新 → latestQuotes 响应式更新 → Header 实时显示
```

---

## 八、关键设计决策

| 决策 | 理由 |
|---|---|
| 新浪 API 而非 AKShare 作为主数据源 | AKShare 底层的东方财富接口在部分网络环境下连接失败 |
| `ta` 而非 `pandas-ta` | pandas-ta 安装困难（依赖 C 编译），ta 纯 Python 即装即用 |
| Python 3.11 而非系统 Python 3.9 | 需要 `X | None` 语法、现代 SSL 库 |
| Vue + ECharts 而非 Streamlit | Streamlit 不支持真 WebSocket 实时推送，ECharts K线图体验优于 Plotly |
| `asyncio.to_thread()` 包装同步库 | AKShare/requests 是同步的，避免阻塞 FastAPI 事件循环 |
| DeepSeek Function Calling | OpenAI 兼容格式，直接用 openai SDK，模型能力强且价格低 |
| 每5秒推送而非实时流 | 新浪非 WebSocket 接口，轮询间隔5秒平衡实时性与请求频率 |

---

## 九、使用示例

在对话面板中输入：
```
分析一下贵州茅台最近的走势
TSLA 的技术指标怎么样
帮我找出今天放量突破的股票
腾讯港股最近表现如何
给我设置一个茅台跌破1300的告警
比较一下宁德时代和比亚迪的估值
600519 的MACD和KDJ指标怎么样
```

---

## 十、构建产物

- 后端服务：`uvicorn backend.main:app` (FastAPI + WebSocket)
- 前端开发：`npm run dev` (Vite HMR)
- 前端生产：`npm run build` → `dist/` 目录
