from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# Swagger/OpenAPI Schema
schema_view = get_schema_view(
    openapi.Info(
        title="Trending Content Aggregator API",
        default_version='v1',
        description="""
        # Trending Content Aggregator System
        
        A comprehensive automated web-scraping and aggregation system that collects trending content 
        from across the internet daily.
        
        ## Features
        - **Automated Daily Scraping**: Collects trending content from multiple sources every midnight
        - **Multi-Source Aggregation**: News, Technology, Business, Social Media, Entertainment, Science, and more
        - **Full Content Extraction**: Complete articles, transcripts, and multimedia
        - **PDF Report Generation**: Comprehensive daily reports by category
        - **Advanced Filtering**: Search and filter by category, source, date, and keywords
        - **Real-time Statistics**: Track trending metrics and engagement
        
        ## Main Endpoints
        - `/api/trending/items/` - Browse all trending items
        - `/api/trending/reports/` - Access daily compiled reports
        - `/api/trending/items/daily/?date=YYYY-MM-DD&category=tech` - Get items by date and category
        - `/api/trending/items/{id}/download/` - Download individual PDF reports
        - `/api/trending/reports/{id}/download/` - Download daily category reports
        - `/api/trending/items/stats/` - View trending statistics
        
        ## Admin Actions
        - `/api/trending/admin/trigger-scrape/` - Manually trigger content scraping
        - `/api/trending/admin/generate-pdfs/` - Manually generate PDF reports
        
        ## Authentication
        Most endpoints are read-only and publicly accessible. Admin actions require authentication.
        """,
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="contact@example.com"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API
    path('api/trending/', include('trending.urls')),
    
    # Swagger/OpenAPI Documentation
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', 
            schema_view.without_ui(cache_timeout=0), 
            name='schema-json'),
    path('swagger/', 
         schema_view.with_ui('swagger', cache_timeout=0), 
         name='schema-swagger-ui'),
    path('redoc/', 
         schema_view.with_ui('redoc', cache_timeout=0), 
         name='schema-redoc'),
    path('', 
         schema_view.with_ui('swagger', cache_timeout=0), 
         name='api-root'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)