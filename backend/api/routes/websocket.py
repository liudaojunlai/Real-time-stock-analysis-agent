from __future__ import annotations
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger
from backend.agent.orchestrator import agent_orchestrator

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self.watched_symbols: dict[str, set] = {}  # ws_id -> set of symbols

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket 连接: 当前 {len(self.active_connections)} 个连接")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        ws_id = id(websocket)
        self.watched_symbols.pop(ws_id, None)
        logger.info(f"WebSocket 断开: 当前 {len(self.active_connections)} 个连接")

    def add_watch(self, websocket: WebSocket, symbol: str):
        ws_id = id(websocket)
        if ws_id not in self.watched_symbols:
            self.watched_symbols[ws_id] = set()
        self.watched_symbols[ws_id].add(symbol)

    def remove_watch(self, websocket: WebSocket, symbol: str):
        ws_id = id(websocket)
        if ws_id in self.watched_symbols:
            self.watched_symbols[ws_id].discard(symbol)

    def get_all_watched_symbols(self) -> set:
        all_symbols = set()
        for symbols in self.watched_symbols.values():
            all_symbols.update(symbols)
        return all_symbols

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

    async def send_personal(self, websocket: WebSocket, message: dict):
        try:
            await websocket.send_json(message)
        except Exception:
            pass


ws_manager = ConnectionManager()


@router.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "chat":
                user_msg = message.get("message", "")
                history = message.get("history", [])

                async for chunk in agent_orchestrator.run_stream(user_msg, history):
                    await ws_manager.send_personal(websocket, chunk)

            elif message.get("type") == "watch":
                symbol = message.get("symbol", "")
                if symbol:
                    ws_manager.add_watch(websocket, symbol)
                    await ws_manager.send_personal(websocket, {
                        "type": "watch_ok", "symbol": symbol
                    })

            elif message.get("type") == "unwatch":
                symbol = message.get("symbol", "")
                ws_manager.remove_watch(websocket, symbol)

            elif message.get("type") == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket 错误: {e}")
        ws_manager.disconnect(websocket)


async def broadcast_alert(notification):
    await ws_manager.broadcast({
        "type": "alert",
        "data": notification.model_dump(mode="json"),
    })


async def push_realtime_quotes():
    """定时推送关注股票的实时行情"""
    from backend.services.data_service import data_service

    symbols = ws_manager.get_all_watched_symbols()
    if not symbols or not ws_manager.active_connections:
        return

    for symbol in symbols:
        try:
            quote = await data_service.get_realtime_quote(symbol)
            await ws_manager.broadcast({
                "type": "price_update",
                "data": {
                    "symbol": quote.symbol,
                    "name": quote.name,
                    "price": quote.price,
                    "change": quote.change,
                    "change_pct": quote.change_pct,
                    "volume": quote.volume,
                    "high": quote.high,
                    "low": quote.low,
                    "timestamp": quote.timestamp.isoformat() if quote.timestamp else None,
                }
            })
        except Exception as e:
            logger.error(f"推送行情失败 {symbol}: {e}")
