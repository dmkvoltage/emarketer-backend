from django.core.management.base import BaseCommand
from django.utils.text import slugify
from trending.models import TrendingCategory, TrendingSource


class Command(BaseCommand):
    help = 'Initialize trending categories and sources'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('Initializing Trending System...'))
        
        # Create Categories
        categories = [
            {
                'name': 'News & Current Affairs',
                'description': 'Breaking news, world events, and current affairs'
            },
            {
                'name': 'Technology & Development',
                'description': 'Tech news, software development, and innovation'
            },
            {
                'name': 'Business & Finance',
                'description': 'Business news, market updates, and financial insights'
            },
            {
                'name': 'Social Media',
                'description': 'Trending topics from social media platforms'
            },
            {
                'name': 'Entertainment & Lifestyle',
                'description': 'Entertainment, celebrity news, and lifestyle content'
            },
            {
                'name': 'Science & Health',
                'description': 'Scientific discoveries, health news, and research'
            },
            {
                'name': 'Sports',
                'description': 'Sports news, scores, and highlights'
            },
            {
                'name': 'Education',
                'description': 'Educational content and learning resources'
            },
            {
                'name': 'Politics',
                'description': 'Political news and government updates'
            },
            {
                'name': 'Other',
                'description': 'Other trending topics'
            },
        ]
        
        self.stdout.write('Creating categories...')
        for cat_data in categories:
            category, created = TrendingCategory.objects.get_or_create(
                slug=slugify(cat_data['name']),
                defaults={
                    'name': cat_data['name'],
                    'description': cat_data['description']
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created category: {category.name}'))
            else:
                self.stdout.write(f'  Category already exists: {category.name}')
        
        # Create Sources
        sources = [
            # News Sources
            {'name': 'CNN', 'url': 'https://www.cnn.com', 'type': 'news'},
            {'name': 'BBC News', 'url': 'https://www.bbc.com/news', 'type': 'news'},
            {'name': 'Reuters', 'url': 'https://www.reuters.com', 'type': 'news'},
            {'name': 'Al Jazeera', 'url': 'https://www.aljazeera.com', 'type': 'news'},
            {'name': 'The Guardian', 'url': 'https://www.theguardian.com', 'type': 'news'},
            
            # Tech Sources
            {'name': 'TechCrunch', 'url': 'https://techcrunch.com', 'type': 'technology'},
            {'name': 'The Verge', 'url': 'https://www.theverge.com', 'type': 'technology'},
            {'name': 'Wired', 'url': 'https://www.wired.com', 'type': 'technology'},
            {'name': 'GitHub Trending', 'url': 'https://github.com/trending', 'type': 'technology'},
            {'name': 'Hacker News', 'url': 'https://news.ycombinator.com', 'type': 'technology'},
            {'name': 'Product Hunt', 'url': 'https://www.producthunt.com', 'type': 'technology'},
            
            # Business Sources
            {'name': 'Bloomberg', 'url': 'https://www.bloomberg.com', 'type': 'business'},
            {'name': 'Forbes', 'url': 'https://www.forbes.com', 'type': 'business'},
            {'name': 'Business Insider', 'url': 'https://www.businessinsider.com', 'type': 'business'},
            {'name': 'Yahoo Finance', 'url': 'https://finance.yahoo.com', 'type': 'business'},
            {'name': 'Financial Times', 'url': 'https://www.ft.com', 'type': 'business'},
            
            # Social Media
            {'name': 'Reddit', 'url': 'https://www.reddit.com', 'type': 'social_media'},
            {'name': 'Twitter/X', 'url': 'https://twitter.com', 'type': 'social_media'},
            {'name': 'YouTube Trending', 'url': 'https://www.youtube.com/feed/trending', 'type': 'social_media'},
            {'name': 'TikTok', 'url': 'https://www.tiktok.com', 'type': 'social_media'},
            
            # Entertainment
            {'name': 'IMDb', 'url': 'https://www.imdb.com', 'type': 'entertainment'},
            {'name': 'Variety', 'url': 'https://variety.com', 'type': 'entertainment'},
            {'name': 'Billboard', 'url': 'https://www.billboard.com', 'type': 'entertainment'},
            
            # Science & Health
            {'name': 'Nature', 'url': 'https://www.nature.com', 'type': 'science'},
            {'name': 'ScienceDaily', 'url': 'https://www.sciencedaily.com', 'type': 'science'},
            {'name': 'New Scientist', 'url': 'https://www.newscientist.com', 'type': 'science'},
            
            # Aggregators
            {'name': 'Google Trends', 'url': 'https://trends.google.com', 'type': 'trending'},
            {'name': 'NewsAPI', 'url': 'https://newsapi.org', 'type': 'api'},
        ]
        
        self.stdout.write('\nCreating sources...')
        for source_data in sources:
            source, created = TrendingSource.objects.get_or_create(
                name=source_data['name'],
                defaults={
                    'url': source_data['url'],
                    'source_type': source_data['type'],
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created source: {source.name}'))
            else:
                self.stdout.write(f'  Source already exists: {source.name}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ Initialization complete!'))
        self.stdout.write(f'Created {TrendingCategory.objects.count()} categories')
        self.stdout.write(f'Created {TrendingSource.objects.count()} sources')