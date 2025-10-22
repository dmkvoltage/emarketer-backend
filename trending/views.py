from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.http import FileResponse, Http404
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import logging

from trending.models import (
    Trending, TrendingCategory, TrendingSource,
    DailyTrendingReport, ScrapingLog
)
from trending.serializers import (
    TrendingListSerializer, TrendingDetailSerializer,
    TrendingCategorySerializer, TrendingSourceSerializer,
    DailyTrendingReportListSerializer, DailyTrendingReportDetailSerializer,
    ScrapingLogSerializer, TrendingStatsSerializer,
    ManualScrapeRequestSerializer
)
from .tasks import scrape_trending_content, generate_daily_pdfs

logger = logging.getLogger(__name__)


class TrendingViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for retrieving trending items.
    
    Provides endpoints to:
    - List all trending items with filtering and search
    - Retrieve individual trending item details
    - Download PDF reports for specific items
    - Get trending statistics
    """
    queryset = Trending.objects.select_related('category', 'source').all()
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category__slug', 'source__name', 'collected_date', 'is_processed', 'processing_status']
    search_fields = ['title', 'summary', 'author', 'tags']
    ordering_fields = ['trending_score', 'collected_date', 'created_at', 'view_count', 'engagement_count']
    ordering = ['-trending_score', '-collected_date']
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return TrendingDetailSerializer
        return TrendingListSerializer
    
    @swagger_auto_schema(
        operation_summary="List all trending items",
        operation_description="Get a paginated list of all trending items with optional filtering by category, source, date, and search.",
        tags=['Trending Items'],
        manual_parameters=[
            openapi.Parameter('category__slug', openapi.IN_QUERY, description="Filter by category slug", type=openapi.TYPE_STRING),
            openapi.Parameter('source__name', openapi.IN_QUERY, description="Filter by source name", type=openapi.TYPE_STRING),
            openapi.Parameter('collected_date', openapi.IN_QUERY, description="Filter by collection date (YYYY-MM-DD)", type=openapi.TYPE_STRING, format='date'),
            openapi.Parameter('search', openapi.IN_QUERY, description="Search in title, summary, author, and tags", type=openapi.TYPE_STRING),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Order by field (prefix with - for descending)", type=openapi.TYPE_STRING),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get trending item details",
        operation_description="Retrieve detailed information about a specific trending item including full content, metadata, and multimedia.",
        tags=['Trending Items']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        method='get',
        operation_summary="Download PDF report",
        operation_description="Download the compiled PDF report for a specific trending item.",
        tags=['Trending Items'],
        responses={
            200: openapi.Response('PDF file', schema=openapi.Schema(type=openapi.TYPE_FILE)),
            404: 'PDF report not found'
        }
    )
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download PDF report for a trending item"""
        trending = self.get_object()
        
        if not trending.pdf_report:
            raise Http404("PDF report not available for this item")
        
        try:
            return FileResponse(
                trending.pdf_report.open('rb'),
                as_attachment=True,
                filename=f"{trending.slug}.pdf"
            )
        except Exception as e:
            logger.error(f"Error downloading PDF: {str(e)}")
            return Response(
                {'error': 'Failed to download PDF'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        method='get',
        operation_summary="Get trending by date",
        operation_description="Get all trending items for a specific date, optionally filtered by category.",
        tags=['Trending Items'],
        manual_parameters=[
            openapi.Parameter('date', openapi.IN_QUERY, description="Date (YYYY-MM-DD)", type=openapi.TYPE_STRING, format='date', required=True),
            openapi.Parameter('category', openapi.IN_QUERY, description="Category slug", type=openapi.TYPE_STRING),
        ]
    )
    @action(detail=False, methods=['get'], url_path='daily')
    def daily(self, request):
        """Get trending items for a specific date"""
        date_str = request.query_params.get('date')
        category_slug = request.query_params.get('category')
        
        if not date_str:
            return Response(
                {'error': 'Date parameter is required (format: YYYY-MM-DD)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from datetime import datetime
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(collected_date=target_date)
        
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        method='get',
        operation_summary="Get trending statistics",
        operation_description="Get comprehensive statistics about trending items, categories, and sources.",
        tags=['Statistics']
    )
    @action(detail=False, methods=['get'], url_path='stats')
    def statistics(self, request):
        """Get trending statistics"""
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        stats = {
            'total_items': Trending.objects.count(),
            'total_categories': TrendingCategory.objects.count(),
            'total_sources': TrendingSource.objects.filter(is_active=True).count(),
            'items_today': Trending.objects.filter(collected_date=today).count(),
            'items_this_week': Trending.objects.filter(collected_date__gte=week_ago).count(),
            'items_this_month': Trending.objects.filter(collected_date__gte=month_ago).count(),
            'top_categories': list(
                Trending.objects.values('category__name')
                .annotate(count=Count('id'))
                .order_by('-count')[:5]
            ),
            'top_sources': list(
                Trending.objects.values('source__name')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            ),
            'recent_reports': DailyTrendingReport.objects.filter(
                report_date__gte=week_ago
            ).count()
        }
        
        serializer = TrendingStatsSerializer(stats)
        return Response(serializer.data)


class DailyTrendingReportViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for daily trending reports.
    
    Provides endpoints to:
    - List all daily reports with filtering
    - Retrieve individual report details
    - Download compiled PDF reports
    """
    queryset = DailyTrendingReport.objects.select_related('category').prefetch_related('trending_items').all()
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['report_date', 'category__slug']
    ordering_fields = ['report_date', 'generated_at', 'total_items']
    ordering = ['-report_date']
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DailyTrendingReportDetailSerializer
        return DailyTrendingReportListSerializer
    
    @swagger_auto_schema(
        operation_summary="List daily reports",
        operation_description="Get a list of all compiled daily trending reports, optionally filtered by date and category.",
        tags=['Daily Reports'],
        manual_parameters=[
            openapi.Parameter('report_date', openapi.IN_QUERY, description="Filter by report date (YYYY-MM-DD)", type=openapi.TYPE_STRING, format='date'),
            openapi.Parameter('category__slug', openapi.IN_QUERY, description="Filter by category slug", type=openapi.TYPE_STRING),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get report details",
        operation_description="Retrieve detailed information about a specific daily report including all trending items.",
        tags=['Daily Reports']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        method='get',
        operation_summary="Download daily report PDF",
        operation_description="Download the compiled PDF report for a specific date and category.",
        tags=['Daily Reports'],
        responses={
            200: openapi.Response('PDF file', schema=openapi.Schema(type=openapi.TYPE_FILE)),
            404: 'Report not found'
        }
    )
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download PDF report"""
        report = self.get_object()
        
        if not report.pdf_file:
            raise Http404("PDF file not available for this report")
        
        try:
            return FileResponse(
                report.pdf_file.open('rb'),
                as_attachment=True,
                filename=f"{report.category.slug}_trends_{report.report_date}.pdf"
            )
        except Exception as e:
            logger.error(f"Error downloading report PDF: {str(e)}")
            return Response(
                {'error': 'Failed to download PDF'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TrendingCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for trending categories.
    """
    queryset = TrendingCategory.objects.all()
    serializer_class = TrendingCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'
    
    @swagger_auto_schema(
        operation_summary="List all categories",
        operation_description="Get a list of all trending categories.",
        tags=['Categories']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get category details",
        operation_description="Retrieve details about a specific category.",
        tags=['Categories']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class TrendingSourceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for trending sources.
    """
    queryset = TrendingSource.objects.all()
    serializer_class = TrendingSourceSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['source_type', 'is_active']
    search_fields = ['name', 'url']
    
    @swagger_auto_schema(
        operation_summary="List all sources",
        operation_description="Get a list of all trending sources.",
        tags=['Sources']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get source details",
        operation_description="Retrieve details about a specific source.",
        tags=['Sources']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class ScrapingLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for scraping logs.
    """
    queryset = ScrapingLog.objects.all()
    serializer_class = ScrapingLogSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status']
    ordering_fields = ['run_date', 'duration_seconds']
    ordering = ['-run_date']
    
    @swagger_auto_schema(
        operation_summary="List scraping logs",
        operation_description="Get a list of all scraping operation logs.",
        tags=['Logs']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get log details",
        operation_description="Retrieve details about a specific scraping log.",
        tags=['Logs']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        method='get',
        operation_summary="Get latest scraping log",
        operation_description="Retrieve the most recent scraping operation log.",
        tags=['Logs']
    )
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get the latest scraping log"""
        try:
            latest_log = ScrapingLog.objects.latest('run_date')
            serializer = self.get_serializer(latest_log)
            return Response(serializer.data)
        except ScrapingLog.DoesNotExist:
            return Response(
                {'message': 'No scraping logs found'},
                status=status.HTTP_404_NOT_FOUND
            )


class AdminActionViewSet(viewsets.ViewSet):
    """
    ViewSet for administrative actions like triggering manual scrapes.
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    @swagger_auto_schema(
        method='post',
        operation_summary="Trigger manual scrape",
        operation_description="Manually trigger the trending content scraping process.",
        tags=['Admin Actions'],
        request_body=ManualScrapeRequestSerializer,
        responses={
            202: openapi.Response('Scraping job queued', schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'message': openapi.Schema(type=openapi.TYPE_STRING),
                    'task_id': openapi.Schema(type=openapi.TYPE_STRING)
                }
            ))
        }
    )
    @action(detail=False, methods=['post'], url_path='trigger-scrape')
    def trigger_scrape(self, request):
        """Manually trigger trending content scraping"""
        serializer = ManualScrapeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Queue the scraping task
            task = scrape_trending_content.delay()
            
            return Response({
                'message': 'Scraping task queued successfully',
                'task_id': task.id,
                'status': 'queued'
            }, status=status.HTTP_202_ACCEPTED)
        
        except Exception as e:
            logger.error(f"Error triggering scrape: {str(e)}")
            return Response(
                {'error': 'Failed to queue scraping task'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        method='post',
        operation_summary="Generate PDFs",
        operation_description="Manually trigger PDF report generation for a specific date.",
        tags=['Admin Actions'],
        manual_parameters=[
            openapi.Parameter('date', openapi.IN_QUERY, description="Target date (YYYY-MM-DD), defaults to today", type=openapi.TYPE_STRING, format='date'),
        ],
        responses={
            202: openapi.Response('PDF generation job queued')
        }
    )
    @action(detail=False, methods=['post'], url_path='generate-pdfs')
    def generate_pdfs(self, request):
        """Manually trigger PDF generation"""
        date_str = request.query_params.get('date')
        
        try:
            if date_str:
                from datetime import datetime
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                task = generate_daily_pdfs.delay(str(target_date))
            else:
                task = generate_daily_pdfs.delay()
            
            return Response({
                'message': 'PDF generation task queued successfully',
                'task_id': task.id,
                'status': 'queued'
            }, status=status.HTTP_202_ACCEPTED)
        
        except Exception as e:
            logger.error(f"Error triggering PDF generation: {str(e)}")
            return Response(
                {'error': 'Failed to queue PDF generation task'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )