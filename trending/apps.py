from django.apps import AppConfig


class TrendingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'trending'
    verbose_name = 'Trending Content Aggregator'
    
    def ready(self):
        # Import signals if you have any
        pass