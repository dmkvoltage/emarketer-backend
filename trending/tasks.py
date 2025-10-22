from celery import shared_task
from django.utils import timezone
from django.conf import settings
from django.utils.text import slugify
from django.core.files.base import ContentFile
from datetime import datetime, timedelta
import asyncio
import logging
from typing import List, Dict

from trending.models import (
    Trending, TrendingCategory, TrendingSource,
    DailyTrendingReport, ScrapingLog
)
from trending.scrapers import TrendingAggregator
from trending.pdf_generator import PDFReportGenerator

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def scrape_trending_content(self):
    """Main task to scrape trending content from all sources"""
    logger.info("=" * 80)
    logger.info("Starting daily trending content scraping task")
    logger.info("=" * 80)
    
    # Create scraping log
    scraping_log = ScrapingLog.objects.create(
        status='running',
        start_time=timezone.now()
    )
    
    try:
        # Run async scraping
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Pass API key from settings to the aggregator
        aggregator = TrendingAggregator(
            news_api_key=getattr(settings, 'NEWSAPI_KEY', None)
        )
        
        # Scrape all sources
        raw_items = loop.run_until_complete(aggregator.scrape_all_sources())
        logger.info(f"Retrieved {len(raw_items)} raw trending items")
        
        # Enrich with full content (limit to avoid overwhelming)
        enriched_items = loop.run_until_complete(
            aggregator.enrich_with_full_content(raw_items, max_items=100)
        )
        logger.info(f"Enriched {len(enriched_items)} items with full content")
        
        # Close all sessions
        loop.run_until_complete(aggregator.close_all())
        loop.close()
        
        # Save to database
        saved_count = save_trending_items(enriched_items)
        logger.info(f"Saved {saved_count} items to database")
        
        # Update log
        scraping_log.total_items_scraped = len(raw_items)
        scraping_log.total_items_processed = saved_count
        scraping_log.status = 'completed'
        scraping_log.end_time = timezone.now()
        scraping_log.duration_seconds = (scraping_log.end_time - scraping_log.start_time).seconds
        scraping_log.save()
        
        # Trigger PDF generation
        generate_daily_pdfs.delay()
        
        logger.info("Trending content scraping completed successfully")
        return {
            'status': 'success',
            'items_scraped': len(raw_items),
            'items_saved': saved_count
        }
    
    except Exception as e:
        logger.error(f"Error in scraping task: {str(e)}", exc_info=True)
        
        scraping_log.status = 'failed'
        scraping_log.error_details = str(e)
        scraping_log.end_time = timezone.now()
        scraping_log.total_errors = 1
        scraping_log.save()
        
        # Retry the task
        raise self.retry(exc=e, countdown=300)  # Retry after 5 minutes


def save_trending_items(items: List[Dict]) -> int:
    """Save scraped items to database"""
    logger.info(f"Preparing to save {len(items)} items to the database.")
    today = timezone.now().date()
    items_to_create = []
    
    # Get existing titles for today to avoid duplicates
    # This is more efficient than querying inside the loop
    existing_titles = set(Trending.objects.filter(
        collected_date=today,
        title__in=[item.get('title', '') for item in items if item.get('title')]
    ).values_list('title', flat=True))
    
    logger.info(f"Found {len(existing_titles)} existing items for today. They will be skipped.")

    for item_data in items:
        try:
            title = item_data.get('title', '')
            if not title:
                logger.debug("Skipping item with no title.")
                continue
            
            if title in existing_titles:
                logger.debug(f"Item already exists for today, skipping: {title}")
                continue

            # Get or create category
            category_name = item_data.get('category', 'other')
            category, _ = TrendingCategory.objects.get_or_create(
                slug=slugify(category_name),
                defaults={'name': category_name.title()}
            )

            # Get or create source
            source_name = item_data.get('source', 'Unknown')
            source, _ = TrendingSource.objects.get_or_create(
                name=source_name,
                defaults={'url': item_data.get('url', ''), 'source_type': category_name}
            )
            source.last_scraped = timezone.now()
            source.save()

            # Prepare Trending object for bulk creation
            items_to_create.append(
                Trending(
                title=title,
                category=category,
                source=source,
                original_url=item_data.get('url', ''),
                summary=item_data.get('description', '')[:5000],
                full_content=item_data.get('full_content', '')[:50000],
                author=item_data.get('author', '')[:255], # Ensure author fits CharField
                thumbnail_url=item_data.get('thumbnail_url', ''),
                image_urls=item_data.get('image_urls', []),
                video_urls=item_data.get('video_urls', []),
                tags=item_data.get('tags', []),
                trending_score=item_data.get('score', 0),
                view_count=item_data.get('views', 0),
                engagement_count=item_data.get('num_comments', 0) + item_data.get('score', 0), # Combine score and comments for engagement
                collected_date=today,
                processing_status='pending',
                extra_metadata=item_data.get('extra_data', {})
                )
            )
        
        except Exception as e:
            logger.error(f"Error saving item {item_data.get('title')}: {str(e)}")
    
    if items_to_create:
        created_items = Trending.objects.bulk_create(items_to_create, ignore_conflicts=True)
        logger.info(f"Successfully bulk-created {len(created_items)} new trending items.")
        return len(created_items)
    
    logger.info("No new items to create after filtering existing ones.")
    return 0


@shared_task(bind=True)
def generate_daily_pdfs(self, target_date=None):
    """Generate PDF reports for all categories"""
    logger.info("Starting PDF generation task")
    
    if target_date is None:
        target_date = timezone.now().date()
    elif isinstance(target_date, str):
        target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
    
    try:
        # Get all items for the date
        items = Trending.objects.filter(
            collected_date=target_date,
            is_published=True
        ).select_related('category', 'source')
        
        if not items.exists():
            logger.warning(f"No items found for {target_date}")
            return {'status': 'no_items', 'date': str(target_date)}
        
        # Group by category
        categories = TrendingCategory.objects.all()
        pdf_generator = PDFReportGenerator()
        generated_count = 0
        
        for category in categories:
            category_items = items.filter(category=category)
            
            if not category_items.exists():
                continue
            
            try:
                logger.info(f"Generating PDF for {category.name} ({category_items.count()} items)")
                
                # Generate PDF
                pdf_content = pdf_generator.generate_category_report(
                    category=category,
                    items=category_items,
                    report_date=target_date
                )
                
                if pdf_content:
                    # Create or update daily report
                    report, created = DailyTrendingReport.objects.get_or_create(
                        report_date=target_date,
                        category=category,
                        defaults={
                            'title': f"{category.name} Trends - {target_date}",
                            'total_items': category_items.count(),
                            'total_sources': category_items.values('source').distinct().count(),
                        }
                    )
                    
                    # Save PDF file
                    filename = f"{category.slug}_trends_{target_date}.pdf"
                    report.pdf_file.save(filename, ContentFile(pdf_content), save=True)
                    report.file_size = len(pdf_content)
                    report.save()
                    
                    # Link items to report
                    report.trending_items.set(category_items)
                    
                    # Mark items as processed
                    category_items.update(
                        is_processed=True,
                        processing_status='completed'
                    )
                    
                    generated_count += 1
                    logger.info(f"PDF generated successfully: {filename}")
            
            except Exception as e:
                logger.error(f"Error generating PDF for {category.name}: {str(e)}")
        
        # Update scraping log
        try:
            latest_log = ScrapingLog.objects.filter(
                run_date__date=target_date
            ).latest('run_date')
            latest_log.total_pdfs_generated = generated_count
            latest_log.save()
        except ScrapingLog.DoesNotExist:
            pass
        
        logger.info(f"PDF generation completed. Generated {generated_count} reports")
        return {
            'status': 'success',
            'date': str(target_date),
            'pdfs_generated': generated_count
        }
    
    except Exception as e:
        logger.error(f"Error in PDF generation task: {str(e)}", exc_info=True)
        raise


@shared_task
def cleanup_old_reports(days_to_keep=30):
    """Clean up old reports to save storage"""
    logger.info(f"Cleaning up reports older than {days_to_keep} days")
    
    cutoff_date = timezone.now().date() - timedelta(days=days_to_keep)
    
    try:
        # Delete old trending items
        old_items = Trending.objects.filter(collected_date__lt=cutoff_date)
        deleted_count = old_items.count()
        old_items.delete()
        
        # Delete old daily reports
        old_reports = DailyTrendingReport.objects.filter(report_date__lt=cutoff_date)
        report_count = old_reports.count()
        old_reports.delete()
        
        # Delete old logs
        old_logs = ScrapingLog.objects.filter(run_date__date__lt=cutoff_date)
        log_count = old_logs.count()
        old_logs.delete()
        
        logger.info(f"Cleanup completed: {deleted_count} items, {report_count} reports, {log_count} logs deleted")
        
        return {
            'status': 'success',
            'items_deleted': deleted_count,
            'reports_deleted': report_count,
            'logs_deleted': log_count
        }
    
    except Exception as e:
        logger.error(f"Error in cleanup task: {str(e)}")
        raise


@shared_task
def test_scrapers():
    """Test task to verify scrapers are working"""
    logger.info("Testing scrapers...")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    aggregator = TrendingAggregator()
    items = loop.run_until_complete(aggregator.scrape_all_sources())
    loop.run_until_complete(aggregator.close_all())
    loop.close()
    
    logger.info(f"Test completed. Retrieved {len(items)} items")
    
    return {
        'status': 'success',
        'items_found': len(items),
        'sample_titles': [item.get('title', '') for item in items[:5]]
    }