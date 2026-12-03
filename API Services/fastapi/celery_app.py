from celery import Celery

celery_app = Celery(
    "trading_tasks",
    broker="redis://redis_sesrver_ip/0",
    backend="redis://redis_sesrver_ip/1",
)
