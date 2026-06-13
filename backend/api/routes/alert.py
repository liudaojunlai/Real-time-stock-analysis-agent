from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel
from backend.services.alert_service import alert_service

router = APIRouter(prefix="/api/alert", tags=["alert"])


class AlertRequest(BaseModel):
    symbol: str
    alert_type: str
    threshold: float | None = None


@router.post("/")
async def create_alert(request: AlertRequest):
    from backend.services.data_service import data_service
    code, name, _market = data_service.resolve_symbol(request.symbol)
    alert_id = alert_service.add_alert(code, name, request.alert_type, request.threshold)
    return {"alert_id": alert_id, "message": f"告警已设置: {name}({code})"}


@router.get("/")
async def list_alerts():
    alerts = alert_service.list_alerts()
    return {"alerts": [a.model_dump() for a in alerts]}


@router.delete("/{alert_id}")
async def delete_alert(alert_id: str):
    success = alert_service.remove_alert(alert_id)
    return {"success": success}


@router.get("/notifications")
async def get_notifications():
    notifications = alert_service.get_notifications()
    return {"notifications": [n.model_dump() for n in notifications]}
