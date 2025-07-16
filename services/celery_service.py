# celery.py
from services import celery_service
from celery.schedules import crontab

celery_service.conf.timezone = 'UTC'

celery_service.conf.beat_schedule = {
    'daily_reminders': {
        'task': 'services.tasks.send_daily_reminders',
        'schedule': crontab(hour=18,minute=0),
    },
    'monthly_user_reports': {
        'task': 'services.tasks.send_monthly_user_reports',
        'schedule': crontab(hour=10, minute=0, day_of_month=1),
    },
    'monthly_admin_report': {
        'task': 'services.tasks.send_admin_monthly_report',
        'schedule': crontab(hour=10, minute=30, day_of_month=1),
    }
}
