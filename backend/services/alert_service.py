from __future__ import annotations
import uuid
from datetime import datetime
from loguru import logger

from backend.models.alert import AlertRule, AlertType, AlertNotification


class AlertService:
    def __init__(self):
        self._alerts: dict[str, AlertRule] = {}
        self._notifications: list[AlertNotification] = []
        self._ws_callback = None

    def set_ws_callback(self, callback):
        self._ws_callback = callback

    def add_alert(self, symbol: str, name: str, alert_type: str, threshold: float | None) -> str:
        alert_id = str(uuid.uuid4())[:8]
        rule = AlertRule(
            id=alert_id,
            symbol=symbol,
            name=name,
            alert_type=AlertType(alert_type),
            threshold=threshold,
            created_at=datetime.now(),
        )
        self._alerts[alert_id] = rule
        logger.info(f"新增告警: {rule}")
        return alert_id

    def remove_alert(self, alert_id: str) -> bool:
        if alert_id in self._alerts:
            del self._alerts[alert_id]
            return True
        return False

    def list_alerts(self) -> list[AlertRule]:
        return list(self._alerts.values())

    async def check_alerts(self):
        """检查所有活跃告警是否触发"""
        from backend.services.data_service import data_service

        for alert_id, rule in list(self._alerts.items()):
            if not rule.active:
                continue
            try:
                quote = await data_service.get_realtime_quote(rule.symbol)
                triggered = False
                message = ""
                current_value = quote.price

                if rule.alert_type == AlertType.PRICE_ABOVE and rule.threshold:
                    if quote.price >= rule.threshold:
                        triggered = True
                        message = f"{rule.name} 价格突破 {rule.threshold}，当前 {quote.price}"
                elif rule.alert_type == AlertType.PRICE_BELOW and rule.threshold:
                    if quote.price <= rule.threshold:
                        triggered = True
                        message = f"{rule.name} 价格跌破 {rule.threshold}，当前 {quote.price}"
                elif rule.alert_type == AlertType.VOLUME_SPIKE:
                    vol_threshold = rule.threshold or 3.0
                    # 简单用涨跌幅变化作为替代指标
                    if abs(quote.change_pct) > 5:
                        triggered = True
                        message = f"{rule.name} 涨跌幅异动 {quote.change_pct}%"
                        current_value = quote.change_pct

                if triggered:
                    notification = AlertNotification(
                        rule_id=alert_id,
                        symbol=rule.symbol,
                        name=rule.name,
                        alert_type=rule.alert_type,
                        message=message,
                        current_value=current_value,
                        threshold=rule.threshold,
                        triggered_at=datetime.now(),
                    )
                    self._notifications.append(notification)
                    rule.active = False
                    logger.info(f"告警触发: {message}")

                    if self._ws_callback:
                        await self._ws_callback(notification)

            except Exception as e:
                logger.error(f"检查告警失败 {rule.symbol}: {e}")

    def get_notifications(self, limit: int = 20) -> list[AlertNotification]:
        return self._notifications[-limit:]


alert_service = AlertService()
