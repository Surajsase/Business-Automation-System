from celery import Celery
from celery.schedules import crontab
from datetime import timedelta

celery_app = Celery(
    "worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

celery_app.conf.task_routes = {
    "app.tasks.scheduler.*": "main-queue"
}

celery_app.conf.beat_schedule = {
    "check-deadlines-every-5-minutes": {
        "task": "app.tasks.scheduler.check_deadlines",
        "schedule": timedelta(minutes=5),
    },
    "auto-sync-emails-every-5-minutes": {
        "task": "app.tasks.scheduler.auto_sync_emails",
        "schedule": timedelta(minutes=5),
    }
}

celery_app.conf.timezone = "UTC"
