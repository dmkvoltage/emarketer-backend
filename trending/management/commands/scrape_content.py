from django.core.management.base import BaseCommand, CommandError
from trending.tasks import scrape_trending_content
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Django management command to manually trigger the trending content scraping task.
    """
    help = 'Manually triggers the Celery task to scrape trending content.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Attempting to queue the scraping task...'))

        try:
            # Use .delay() to queue the task with Celery
            task = scrape_trending_content.delay()
            self.stdout.write(self.style.SUCCESS(
                f'Successfully queued scraping task. Task ID: {task.id}'
            ))
            self.stdout.write('Check your Celery worker terminal for progress.')
        except Exception as e:
            logger.error(f"Failed to queue scraping task from management command: {e}", exc_info=True)
            raise CommandError(f'Failed to queue scraping task. Is your broker (Redis) running? Error: {e}')
