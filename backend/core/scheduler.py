from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from config.settings import get_settings
from backend.services.alert_service import alert_service

scheduler = AsyncIOScheduler()


def setup_scheduler():
    settings = get_settings()

    scheduler.add_job(
        alert_service.check_alerts,
        "interval",
        seconds=settings.alert_check_interval,
        id="check_alerts",
        replace_existing=True,
    )

    # 实时行情推送：每5秒推一次关注股票的最新价
    from backend.api.routes.websocket import push_realtime_quotes
    scheduler.add_job(
        push_realtime_quotes,
        "interval",
        seconds=5,
        id="push_quotes",
        replace_existing=True,
    )

    scheduler.start()
    logger.info(f"调度器启动: 告警每{settings.alert_check_interval}s, 行情推送每5s")


def shutdown_scheduler():
    scheduler.shutdown()
    logger.info("调度器关闭")
