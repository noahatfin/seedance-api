from app.worker.celery_app import celery_app

celery_app.conf.beat_schedule = {
    "health-check-every-30-min": {
        "task": "check_account_health",
        "schedule": 1800.0,
    },
}
