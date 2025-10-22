from rest_framework import serializers
from trending.models import Trending, TrendingCategory, TrendingSource, DailyTrendingReport, ScrapingLog


class TrendingCategorySerializer(serializers.ModelSerializer):
    """Serializer for trending categories"""
    trending_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TrendingCategory
        fields = ['id', 'name', 'slug', 'description', 'trending_count', 'created_at']
    
    def get_trending_count(self, obj):
        return obj.trending_items.count()


class TrendingSourceSerializer(serializers.ModelSerializer):
    """Serializer for trending sources"""
    
    class Meta:
        model = TrendingSource
        fields = ['id', 'name', 'url', 'source_type', 'is_active', 'last_scraped', 'created_at']


class TrendingListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing trending items"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    source_name = serializers.CharField(source='source.name', read_only=True)
    
    class Meta:
        model = Trending
        fields = [
            'id', 'title', 'slug', 'category_name', 'source_name',
            'excerpt', 'original_url', 'thumbnail_url', 'trending_score',
            'collected_date', 'created_at', 'is_processed', 'processing_status'
        ]


class TrendingDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for individual trending items"""
    category = TrendingCategorySerializer(read_only=True)
    source = TrendingSourceSerializer(read_only=True)
    pdf_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Trending
        fields = [
            'id', 'title', 'slug', 'category', 'source',
            'summary', 'excerpt', 'full_content', 'original_url',
            'related_urls', 'author', 'publication_date', 'tags',
            'keywords', 'thumbnail_url', 'image_urls', 'video_urls',
            'trending_score', 'view_count', 'engagement_count',
            'pdf_report', 'pdf_url', 'collected_date', 'created_at',
            'updated_at', 'is_processed', 'processing_status',
            'extra_metadata'
        ]
    
    def get_pdf_url(self, obj):
        request = self.context.get('request')
        if obj.pdf_report and request:
            return request.build_absolute_uri(obj.pdf_report.url)
        return None


class DailyTrendingReportListSerializer(serializers.ModelSerializer):
    """Serializer for listing daily reports"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    pdf_url = serializers.SerializerMethodField()
    file_size_mb = serializers.SerializerMethodField()
    
    class Meta:
        model = DailyTrendingReport
        fields = [
            'id', 'report_date', 'category_name', 'title',
            'total_items', 'total_sources', 'pdf_url',
            'file_size_mb', 'generated_at'
        ]
    
    def get_pdf_url(self, obj):
        request = self.context.get('request')
        if obj.pdf_file and request:
            return request.build_absolute_uri(obj.pdf_file.url)
        return None
    
    def get_file_size_mb(self, obj):
        if obj.file_size:
            return round(obj.file_size / (1024 * 1024), 2)
        return 0


class DailyTrendingReportDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for daily reports"""
    category = TrendingCategorySerializer(read_only=True)
    trending_items = TrendingListSerializer(many=True, read_only=True)
    pdf_url = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    file_size_mb = serializers.SerializerMethodField()
    
    class Meta:
        model = DailyTrendingReport
        fields = [
            'id', 'report_date', 'category', 'title',
            'pdf_file', 'pdf_url', 'download_url',
            'trending_items', 'total_items', 'total_sources',
            'file_size_mb', 'generated_at'
        ]
    
    def get_pdf_url(self, obj):
        request = self.context.get('request')
        if obj.pdf_file and request:
            return request.build_absolute_uri(obj.pdf_file.url)
        return None
    
    def get_download_url(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(
                f'/api/trending/reports/{obj.id}/download/'
            )
        return None
    
    def get_file_size_mb(self, obj):
        if obj.file_size:
            return round(obj.file_size / (1024 * 1024), 2)
        return 0


class ScrapingLogSerializer(serializers.ModelSerializer):
    """Serializer for scraping logs"""
    duration_minutes = serializers.SerializerMethodField()
    
    class Meta:
        model = ScrapingLog
        fields = [
            'id', 'run_date', 'status', 'total_items_scraped',
            'total_items_processed', 'total_pdfs_generated',
            'total_errors', 'start_time', 'end_time',
            'duration_seconds', 'duration_minutes', 'log_details',
            'error_details'
        ]
    
    def get_duration_minutes(self, obj):
        if obj.duration_seconds:
            return round(obj.duration_seconds / 60, 2)
        return None


class TrendingStatsSerializer(serializers.Serializer):
    """Serializer for trending statistics"""
    total_items = serializers.IntegerField()
    total_categories = serializers.IntegerField()
    total_sources = serializers.IntegerField()
    items_today = serializers.IntegerField()
    items_this_week = serializers.IntegerField()
    items_this_month = serializers.IntegerField()
    top_categories = serializers.ListField()
    top_sources = serializers.ListField()
    recent_reports = serializers.IntegerField()


class ManualScrapeRequestSerializer(serializers.Serializer):
    """Serializer for manual scrape requests"""
    target_date = serializers.DateField(required=False, help_text="Target date for scraping (default: today)")
    categories = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="Specific categories to scrape (default: all)"
    )
    force_refresh = serializers.BooleanField(
        default=False,
        help_text="Force refresh even if data exists for the date"
    )