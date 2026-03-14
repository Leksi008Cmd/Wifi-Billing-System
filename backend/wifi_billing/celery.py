"""Celery configuration for WiFi Billing System"""

import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'wifi_billing.settings')

app = Celery('wifi_billing')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure Celery
app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone=settings.TIME_ZONE,
    enable_utc=True,
    result_expires=3600,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Beat schedule for periodic tasks
app.conf.beat_schedule = {
    'check-expired-subscriptions': {
        'task': 'billing.tasks.check_expired_subscriptions',
        'schedule': 60.0,  # Every minute
    },
    'cleanup-old-sessions': {
        'task': 'networking.tasks.cleanup_old_sessions',
        'schedule': 300.0,  # Every 5 minutes
    },
    'generate-daily-reports': {
        'task': 'management.tasks.generate_daily_reports',
        'schedule': 86400.0,  # Daily
    },
    'backup-database': {
        'task': 'management.tasks.backup_database',
        'schedule': 86400.0,  # Daily
    },
    'sync-router-status': {
        'task': 'networking.tasks.sync_router_status',
        'schedule': 300.0,  # Every 5 minutes
    },
    'send-expiry-notifications': {
        'task': 'billing.tasks.send_expiry_notifications',
        'schedule': 3600.0,  # Every hour
    },
}
