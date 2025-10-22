from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count
from trending.models import (
    Trending, TrendingCategory, TrendingSource,
    DailyTrendingReport, ScrapingLog
)


@admin.register(TrendingCategory)
class TrendingCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'item_count', 'created_at']
    search_fields = ['name', 'slug', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'item_count']
    
    def item_count(self, obj):
        count = obj.trending_items.count()
        return format_html(
            '<a href="{}?category__id__exact={}">{} items</a>',
            reverse('admin:trending_trending_changelist'),
            obj.id,
            count
        )
    item_count.short_description = 'Trending Items'


@admin.register(TrendingSource)
class TrendingSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'source_type', 'is_active', 'last_scraped', 'item_count', 'created_at']
    list_filter = ['source_type', 'is_active', 'last_scraped']
    search_fields = ['name', 'url']
    readonly_fields = ['last_scraped', 'created_at', 'item_count']
    list_editable = ['is_active']
    
    def item_count(self, obj):
        count = obj.trending_items.count()
        return format_html(
            '<a href="{}?source__id__exact={}">{} items</a>',
            reverse('admin:trending_trending_changelist'),
            obj.id,
            count
        )
    item_count.short_description = 'Trending Items'


@admin.register(Trending)
class TrendingAdmin(admin.ModelAdmin):
    list_display = [
        'title_short', 'category', 'source', 'trending_score',
        'collected_date', 'processing_status', 'is_published',
        'view_pdf'
    ]
    list_filter = [
        'category', 'source', 'collected_date',
        'processing_status', 'is_published', 'is_processed'
    ]
    search_fields = ['title', 'summary', 'author', 'tags']
    readonly_fields = [
        'id', 'slug', 'created_at', 'updated_at',
        'view_url', 'view_pdf_link'
    ]
    list_editable = ['is_published']
    date_hierarchy = 'collected_date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'id', 'title', 'slug', 'category', 'source',
                'is_published', 'processing_status'
            )
        }),
        ('Content', {
            'fields': ('summary', 'excerpt', 'full_content')
        }),
        ('URLs & Links', {
            'fields': ('original_url', 'view_url', 'related_urls')
        }),
        ('Metadata', {
            'fields': (
                'author', 'publication_date', 'tags',
                'keywords', 'extra_metadata'
            )
        }),
        ('Multimedia', {
            'fields': ('thumbnail_url', 'image_urls', 'video_urls')
        }),
        ('Metrics', {
            'fields': (
                'trending_score', 'view_count', 'engagement_count'
            )
        }),
        ('PDF Report', {
            'fields': ('pdf_report', 'view_pdf_link', 'is_processed')
        }),
        ('System Information', {
            'fields': (
                'collected_date', 'created_at', 'updated_at',
                'error_log'
            ),
            'classes': ('collapse',)
        }),
    )
    
    def title_short(self, obj):
        return obj.title[:60] + '...' if len(obj.title) > 60 else obj.title
    title_short.short_description = 'Title'
    
    def view_url(self, obj):
        if obj.original_url:
            return format_html(
                '<a href="{}" target="_blank">View Source</a>',
                obj.original_url
            )
        return '-'
    view_url.short_description = 'Source URL'
    
    def view_pdf(self, obj):
        if obj.pdf_report:
            return format_html(
                '<a href="{}" target="_blank">📄 PDF</a>',
                obj.pdf_report.url
            )
        return '-'
    view_pdf.short_description = 'PDF'
    
    def view_pdf_link(self, obj):
        if obj.pdf_report:
            return format_html(
                '<a href="{}" target="_blank">Download PDF Report</a>',
                obj.pdf_report.url
            )
        return 'No PDF available'
    view_pdf_link.short_description = 'PDF Report'
    
    actions = ['mark_as_published', 'mark_as_unpublished', 'mark_as_processed']
    
    def mark_as_published(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} items marked as published.')
    mark_as_published.short_description = 'Mark selected as published'
    
    def mark_as_unpublished(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} items marked as unpublished.')
    mark_as_unpublished.short_description = 'Mark selected as unpublished'
    
    def mark_as_processed(self, request, queryset):
        updated = queryset.update(is_processed=True, processing_status='completed')
        self.message_user(request, f'{updated} items marked as processed.')
    mark_as_processed.short_description = 'Mark selected as processed'


@admin.register(DailyTrendingReport)
class DailyTrendingReportAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'category', 'report_date',
        'total_items', 'total_sources', 'file_size_display',
        'generated_at', 'download_link'
    ]
    list_filter = ['category', 'report_date', 'generated_at']
    search_fields = ['title']
    readonly_fields = [
        'id', 'generated_at', 'file_size',
        'view_pdf_link', 'item_list'
    ]
    date_hierarchy = 'report_date'
    
    fieldsets = (
        ('Report Information', {
            'fields': ('id', 'report_date', 'category', 'title')
        }),
        ('Statistics', {
            'fields': ('total_items', 'total_sources', 'file_size')
        }),
        ('PDF File', {
            'fields': ('pdf_file', 'view_pdf_link')
        }),
        ('Included Items', {
            'fields': ('item_list',),
            'classes': ('collapse',)
        }),
        ('System Information', {
            'fields': ('generated_at',),
            'classes': ('collapse',)
        }),
    )
    
    def file_size_display(self, obj):
        if obj.file_size:
            mb = obj.file_size / (1024 * 1024)
            return f'{mb:.2f} MB'
        return '-'
    file_size_display.short_description = 'File Size'
    
    def download_link(self, obj):
        if obj.pdf_file:
            return format_html(
                '<a href="{}" target="_blank">📥 Download</a>',
                obj.pdf_file.url
            )
        return '-'
    download_link.short_description = 'Download'
    
    def view_pdf_link(self, obj):
        if obj.pdf_file:
            return format_html(
                '<a href="{}" target="_blank" class="button">View PDF Report</a>',
                obj.pdf_file.url
            )
        return 'No PDF available'
    view_pdf_link.short_description = 'PDF Report'
    
    def item_list(self, obj):
        items = obj.trending_items.all()[:50]  # Limit to 50 for performance
        if items:
            html = '<ul>'
            for item in items:
                html += format_html(
                    '<li><a href="{}">{}</a></li>',
                    reverse('admin:trending_trending_change', args=[item.id]),
                    item.title
                )
            html += '</ul>'
            if obj.trending_items.count() > 50:
                html += f'<p>... and {obj.trending_items.count() - 50} more items</p>'
            return format_html(html)
        return 'No items'
    item_list.short_description = 'Trending Items'


@admin.register(ScrapingLog)
class ScrapingLogAdmin(admin.ModelAdmin):
    list_display = [
        'run_date', 'status', 'total_items_scraped',
        'total_items_processed', 'total_pdfs_generated',
        'total_errors', 'duration_display'
    ]
    list_filter = ['status', 'run_date']
    search_fields = ['error_details', 'log_details']
    readonly_fields = [
        'id', 'run_date', 'start_time', 'end_time',
        'duration_seconds', 'log_details_display'
    ]
    date_hierarchy = 'run_date'
    
    fieldsets = (
        ('Run Information', {
            'fields': ('id', 'run_date', 'status')
        }),
        ('Statistics', {
            'fields': (
                'total_items_scraped', 'total_items_processed',
                'total_pdfs_generated', 'total_errors'
            )
        }),
        ('Timing', {
            'fields': ('start_time', 'end_time', 'duration_seconds')
        }),
        ('Details', {
            'fields': ('log_details_display', 'error_details'),
            'classes': ('collapse',)
        }),
    )
    
    def duration_display(self, obj):
        if obj.duration_seconds:
            minutes = obj.duration_seconds // 60
            seconds = obj.duration_seconds % 60
            return f'{minutes}m {seconds}s'
        return '-'
    duration_display.short_description = 'Duration'
    
    def log_details_display(self, obj):
        if obj.log_details:
            import json
            return format_html(
                '<pre>{}</pre>',
                json.dumps(obj.log_details, indent=2)
            )
        return '-'
    log_details_display.short_description = 'Log Details'
    
    def has_add_permission(self, request):
        # Logs are created automatically, don't allow manual creation
        return False
    
    def has_change_permission(self, request, obj=None):
        # Logs are read-only
        return False


# Customize admin site
admin.site.site_header = "Trending Content Aggregator Administration"
admin.site.site_title = "Trending Admin"
admin.site.index_title = "Trending Content Management"