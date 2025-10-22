from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils import timezone
import uuid


class TrendingCategory(models.Model):
    """Categories for organizing trending content"""
    CATEGORY_CHOICES = [
        ('news', 'News & Current Affairs'),
        ('technology', 'Technology & Development'),
        ('business', 'Business & Finance'),
        ('social_media', 'Social Media'),
        ('entertainment', 'Entertainment & Lifestyle'),
        ('science', 'Science & Health'),
        ('sports', 'Sports'),
        ('education', 'Education'),
        ('politics', 'Politics'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Trending Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class TrendingSource(models.Model):
    """Sources where trending content is scraped from"""
    name = models.CharField(max_length=200)
    url = models.URLField()
    source_type = models.CharField(max_length=50)  # e.g., 'news', 'social', 'api'
    is_active = models.BooleanField(default=True)
    last_scraped = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.source_type})"


class Trending(models.Model):
    """Main model for storing trending content and reports"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Basic Information
    title = models.CharField(max_length=500)
    slug = models.SlugField(max_length=550, unique=True)
    category = models.ForeignKey(
        TrendingCategory, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='trending_items'
    )
    source = models.ForeignKey(
        TrendingSource,
        on_delete=models.SET_NULL,
        null=True,
        related_name='trending_items'
    )
    
    # Content
    summary = models.TextField(help_text="Full readable content or transcript")
    excerpt = models.TextField(max_length=500, blank=True, help_text="Short excerpt for listings")
    full_content = models.TextField(blank=True, help_text="Complete extracted content")
    
    # URLs and References
    original_url = models.URLField(max_length=1000)
    related_urls = models.JSONField(default=list, blank=True, help_text="Additional related URLs")
    
    # Metadata
    author = models.CharField(max_length=200, blank=True)
    publication_date = models.DateTimeField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)
    keywords = models.JSONField(default=list, blank=True)
    
    # Multimedia
    thumbnail_url = models.URLField(max_length=1000, blank=True)
    image_urls = models.JSONField(default=list, blank=True)
    video_urls = models.JSONField(default=list, blank=True)
    
    # Engagement Metrics
    trending_score = models.FloatField(default=0.0, help_text="Algorithm-calculated trending score")
    view_count = models.IntegerField(default=0, blank=True, null=True)
    engagement_count = models.IntegerField(default=0, blank=True, null=True)
    
    # PDF Report
    pdf_report = models.FileField(
        upload_to='trending/reports/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
        blank=True,
        null=True
    )
    
    # Timestamps
    collected_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Status
    is_processed = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    processing_status = models.CharField(
        max_length=50,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending'
    )
    error_log = models.TextField(blank=True)
    
    # Additional Metadata
    extra_metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-collected_date', '-created_at']
        indexes = [
            models.Index(fields=['-collected_date', 'category']),
            models.Index(fields=['category', '-trending_score']),
            models.Index(fields=['source', '-collected_date']),
        ]
        verbose_name = "Trending Item"
        verbose_name_plural = "Trending Items"
    
    def __str__(self):
        return f"{self.title} - {self.collected_date}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.title)[:500]
            self.slug = f"{base_slug}-{str(self.id)[:8]}"
        
        if self.full_content and not self.excerpt:
            self.excerpt = self.full_content[:497] + '...' if len(self.full_content) > 500 else self.full_content
        
        super().save(*args, **kwargs)


class DailyTrendingReport(models.Model):
    """Compiled daily reports by category"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    report_date = models.DateField()
    category = models.ForeignKey(
        TrendingCategory,
        on_delete=models.CASCADE,
        related_name='daily_reports'
    )
    
    title = models.CharField(max_length=300)
    
    # Report Content
    pdf_file = models.FileField(
        upload_to='trending/daily_reports/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])]
    )
    
    # Items included in this report
    trending_items = models.ManyToManyField(Trending, related_name='daily_reports')
    
    # Statistics
    total_items = models.IntegerField(default=0)
    total_sources = models.IntegerField(default=0)
    
    # Metadata
    generated_at = models.DateTimeField(auto_now_add=True)
    file_size = models.IntegerField(default=0, help_text="File size in bytes")
    
    class Meta:
        ordering = ['-report_date', 'category']
        unique_together = ['report_date', 'category']
        verbose_name = "Daily Trending Report"
        verbose_name_plural = "Daily Trending Reports"
    
    def __str__(self):
        return f"{self.category.name} - {self.report_date}"


class ScrapingLog(models.Model):
    """Log of scraping operations"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    run_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('started', 'Started'),
            ('running', 'Running'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='started'
    )
    
    # Statistics
    total_items_scraped = models.IntegerField(default=0)
    total_items_processed = models.IntegerField(default=0)
    total_pdfs_generated = models.IntegerField(default=0)
    total_errors = models.IntegerField(default=0)
    
    # Timing
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    
    # Details
    log_details = models.JSONField(default=dict, blank=True)
    error_details = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-run_date']
        verbose_name = "Scraping Log"
        verbose_name_plural = "Scraping Logs"
    
    def __str__(self):
        return f"Scraping Run - {self.run_date} ({self.status})"