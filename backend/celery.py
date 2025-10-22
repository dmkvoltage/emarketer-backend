import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

# Create Celery app
app = Celery('backend')

# Load config from Django settings with CELERY namespace
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()

# Configure Celery Beat Schedule for automated tasks
app.conf.beat_schedule = {
    # Run trending scraper every day at midnight
    'scrape-trending-content-daily': {
        'task': 'trending.tasks.scrape_trending_content',
        'schedule': crontab(hour=0, minute=0),  # Every day at 00:00
        'options': {
            'expires': 3600 * 12,  # Task expires after 12 hours
        }
    },
    
    # Alternative: Run every 6 hours for more frequent updates
    # 'scrape-trending-content-frequent': {
    #     'task': 'trending.tasks.scrape_trending_content',
    #     'schedule': crontab(minute=0, hour='*/6'),  # Every 6 hours
    # },
    
    # Clean up old reports weekly (Sunday at 2 AM)
    'cleanup-old-reports': {
        'task': 'trending.tasks.cleanup_old_reports',
        'schedule': crontab(hour=2, minute=0, day_of_week=0),  # Sunday at 02:00
        'kwargs': {'days_to_keep': 30}
    },
    
    # Optional: Test scrapers every hour (for debugging)
    # 'test-scrapers-hourly': {
    #     'task': 'trending.tasks.test_scrapers',
    #     'schedule': crontab(minute=0),  # Every hour
    # },
}

# Additional Celery configurations
app.conf.update(
    # Task settings
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Task execution settings
    task_track_started=True,
    task_time_limit=3600 * 4,  # 4 hours hard limit
    task_soft_time_limit=3600 * 3,  # 3 hours soft limit
    
    # Result backend settings
    result_expires=3600 * 24,  # Results expire after 24 hours
    result_backend_transport_options={
        'master_name': 'mymaster',
    },
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task to test Celery configuration"""
    print(f'Request: {self.request!r}')