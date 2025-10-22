from django.urls import path, include
from rest_framework.routers import DefaultRouter
from trending.views import (
    TrendingViewSet,
    DailyTrendingReportViewSet,
    TrendingCategoryViewSet,
    TrendingSourceViewSet,
    ScrapingLogViewSet,
    AdminActionViewSet
)

app_name = 'trending'

# Create router and register viewsets
router = DefaultRouter()
router.register(r'items', TrendingViewSet, basename='trending-items')
router.register(r'reports', DailyTrendingReportViewSet, basename='daily-reports')
router.register(r'categories', TrendingCategoryViewSet, basename='categories')
router.register(r'sources', TrendingSourceViewSet, basename='sources')
router.register(r'logs', ScrapingLogViewSet, basename='scraping-logs')
router.register(r'admin', AdminActionViewSet, basename='admin-actions')

urlpatterns = [
    path('', include(router.urls)),
]