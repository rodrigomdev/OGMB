from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from ogmb.core.config import settings

celery_app = Celery(
    "ogmb",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["ogmb.workers.tasks.ingestion_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="America/Belem",
    enable_utc=True,
    beat_schedule={
        "ingest-official-sources-weekly": {
            "task": "ogmb.ingest_all_official_connectors",
            "schedule": crontab(hour=3, minute=0, day_of_week="sun"),
            "args": (2024,),
        },
    },
)
