from __future__ import annotations
import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.api.routes import stock, analysis, chat, alert, websocket
from backend.services.data_service import data_service
from backend.services.alert_service import alert_service
from backend.api.routes.websocket import broadcast_alert
from backend.core.scheduler import setup_scheduler, shutdown_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("股票分析 Agent 启动中...")
    await data_service.init_stock_list()
    alert_service.set_ws_callback(broadcast_alert)
    setup_scheduler()
    logger.info("启动完成")
    yield
    shutdown_scheduler()
    logger.info("服务关闭")


app = FastAPI(
    title="股票分析 Agent",
    description="基于 DeepSeek 大模型的实时股票分析系统",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stock.router)
app.include_router(analysis.router)
app.include_router(chat.router)
app.include_router(alert.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {
        "name": "股票分析 Agent",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
