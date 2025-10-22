import asyncio
import aiohttp
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import logging
import random
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import json
import re

logger = logging.getLogger(__name__)


class UserAgentRotator:
    """Rotate user agents to avoid detection"""
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]
    
    @classmethod
    def get_random(cls):
        return random.choice(cls.USER_AGENTS)


class ProxyRotator:
    """Manage proxy rotation (configure with your proxy list)"""
    def __init__(self):
        self.proxies = []
        # Add your proxies here or load from environment/database
        # self.proxies = ['http://proxy1:port', 'http://proxy2:port']
    
    def get_random(self):
        if self.proxies:
            return {'http': random.choice(self.proxies), 'https': random.choice(self.proxies)}
        return None


class RateLimiter:
    """Simple rate limiter"""
    def __init__(self, max_requests_per_minute=60):
        self.max_requests = max_requests_per_minute
        self.requests = []
    
    async def wait_if_needed(self):
        now = time.time()
        # Remove requests older than 1 minute
        self.requests = [req_time for req_time in self.requests if now - req_time < 60]
        
        if len(self.requests) >= self.max_requests:
            sleep_time = 60 - (now - self.requests[0])
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
        
        self.requests.append(now)


class BaseScraper:
    """Base class for all scrapers"""
    def __init__(self):
        self.rate_limiter = RateLimiter(max_requests_per_minute=30)
        self.proxy_rotator = ProxyRotator()
        self.session = None
    
    def get_headers(self):
        return {
            'User-Agent': UserAgentRotator.get_random(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    async def fetch_url(self, url: str, max_retries=3) -> Optional[str]:
        """Fetch URL with retry logic"""
        await self.rate_limiter.wait_if_needed()
        
        for attempt in range(max_retries):
            try:
                if not self.session:
                    self.session = aiohttp.ClientSession()
                
                async with self.session.get(
                    url,
                    headers=self.get_headers(),
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        logger.warning(f"HTTP {response.status} for {url}")
            except Exception as e:
                logger.error(f"Error fetching {url} (attempt {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return None
    
    async def close(self):
        if self.session:
            await self.session.close()


class GoogleTrendsScraper(BaseScraper):
    """Scrape trending topics from Google Trends"""
    async def get_trending(self) -> List[Dict[str, Any]]:
        url = "https://trends.google.com/trends/trendingsearches/daily/rss?geo=US"
        content = await self.fetch_url(url)
        
        if not content:
            return []
        
        soup = BeautifulSoup(content, 'xml')
        items = []
        
        for item in soup.find_all('item'):
            try:
                title = item.find('title').text if item.find('title') else ''
                link = item.find('link').text if item.find('link') else ''
                description = item.find('description').text if item.find('description') else ''
                pub_date = item.find('pubDate').text if item.find('pubDate') else ''
                
                items.append({
                    'title': title,
                    'url': link,
                    'description': description,
                    'source': 'Google Trends',
                    'category': 'trending',
                    'publication_date': pub_date,
                })
            except Exception as e:
                logger.error(f"Error parsing Google Trends item: {str(e)}")
        
        return items


class RedditTrendingScraper(BaseScraper):
    """Scrape trending posts from Reddit"""
    async def get_trending(self, subreddits: List[str] = None) -> List[Dict[str, Any]]:
        if subreddits is None:
            subreddits = ['all', 'popular', 'news', 'worldnews', 'technology', 'science']
        
        items = []
        
        for subreddit in subreddits:
            url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=25"
            
            try:
                content = await self.fetch_url(url)
                if not content:
                    continue
                
                data = json.loads(content)
                
                for post in data.get('data', {}).get('children', []):
                    post_data = post.get('data', {})
                    
                    items.append({
                        'title': post_data.get('title', ''),
                        'url': f"https://reddit.com{post_data.get('permalink', '')}",
                        'description': post_data.get('selftext', '')[:500],
                        'source': f"Reddit - r/{subreddit}",
                        'category': 'social_media',
                        'author': post_data.get('author', ''),
                        'score': post_data.get('score', 0),
                        'num_comments': post_data.get('num_comments', 0),
                        'created_utc': datetime.fromtimestamp(post_data.get('created_utc', 0)),
                    })
            except Exception as e:
                logger.error(f"Error scraping Reddit r/{subreddit}: {str(e)}")
        
        return items


class GithubTrendingScraper(BaseScraper):
    """Scrape GitHub trending repositories"""
    async def get_trending(self, language: str = None) -> List[Dict[str, Any]]:
        url = "https://github.com/trending"
        if language:
            url += f"/{language}"
        
        content = await self.fetch_url(url)
        if not content:
            return []
        
        soup = BeautifulSoup(content, 'html.parser')
        items = []
        
        for article in soup.find_all('article', class_='Box-row'):
            try:
                h2 = article.find('h2')
                if not h2:
                    continue
                
                repo_link = h2.find('a')
                repo_name = repo_link.get('href', '').strip('/') if repo_link else ''
                repo_url = urljoin('https://github.com', repo_link.get('href', '')) if repo_link else ''
                
                description_elem = article.find('p', class_='col-9')
                description = description_elem.text.strip() if description_elem else ''
                
                stars_elem = article.find('span', class_='d-inline-block float-sm-right')
                stars = stars_elem.text.strip() if stars_elem else '0'
                
                items.append({
                    'title': f"GitHub: {repo_name}",
                    'url': repo_url,
                    'description': description,
                    'source': 'GitHub Trending',
                    'category': 'technology',
                    'extra_data': {
                        'stars': stars,
                        'language': language or 'all',
                    }
                })
            except Exception as e:
                logger.error(f"Error parsing GitHub trending item: {str(e)}")
        
        return items


class NewsAPIScraper(BaseScraper):
    """Scrape news from NewsAPI (requires API key)"""
    def __init__(self, api_key: str = None):
        super().__init__()
        self.api_key = api_key or ''  # Set your NewsAPI key
    
    async def get_trending(self, category: str = None) -> List[Dict[str, Any]]:
        if not self.api_key:
            logger.warning("NewsAPI key not configured")
            return []
        
        url = f"https://newsapi.org/v2/top-headlines?country=us&pageSize=100"
        if category:
            url += f"&category={category}"
        
        headers = self.get_headers()
        headers['X-Api-Key'] = self.api_key
        
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    items = []
                    
                    for article in data.get('articles', []):
                        items.append({
                            'title': article.get('title', ''),
                            'url': article.get('url', ''),
                            'description': article.get('description', ''),
                            'full_content': article.get('content', ''),
                            'source': article.get('source', {}).get('name', 'Unknown'),
                            'category': 'news',
                            'author': article.get('author', ''),
                            'publication_date': article.get('publishedAt', ''),
                            'thumbnail_url': article.get('urlToImage', ''),
                        })
                    
                    return items
        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {str(e)}")
        
        return []


class ContentExtractor:
    """Extract full content from URLs"""
    @staticmethod
    async def extract_article_content(url: str) -> Dict[str, Any]:
        """Extract full article content from a URL"""
        try:
            scraper = BaseScraper()
            content = await scraper.fetch_url(url)
            await scraper.close()
            
            if not content:
                return {}
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "aside"]):
                script.decompose()
            
            # Try to find article content
            article = None
            for selector in ['article', '[role="main"]', '.article-body', '.post-content', 'main']:
                article = soup.select_one(selector)
                if article:
                    break
            
            if not article:
                article = soup.find('body')
            
            # Extract text
            full_text = article.get_text(separator='\n', strip=True) if article else ''
            
            # Extract images
            images = []
            for img in soup.find_all('img'):
                src = img.get('src', '')
                if src:
                    images.append(urljoin(url, src))
            
            # Extract metadata
            title = ''
            title_tag = soup.find('title') or soup.find('h1')
            if title_tag:
                title = title_tag.get_text(strip=True)
            
            author = ''
            author_meta = soup.find('meta', {'name': 'author'}) or soup.find('meta', {'property': 'article:author'})
            if author_meta:
                author = author_meta.get('content', '')
            
            return {
                'title': title,
                'full_content': full_text,
                'images': images[:10],  # Limit to 10 images
                'author': author,
                'extracted_at': datetime.now().isoformat(),
            }
        
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {str(e)}")
            return {}


class TrendingAggregator:
    """Main aggregator that coordinates all scrapers"""
    def __init__(self, news_api_key: Optional[str] = None):
        self.google_scraper = GoogleTrendsScraper()
        self.reddit_scraper = RedditTrendingScraper()
        self.github_scraper = GithubTrendingScraper()
        self.news_scraper = NewsAPIScraper(api_key=news_api_key)
        self.content_extractor = ContentExtractor()
    
    async def scrape_all_sources(self) -> List[Dict[str, Any]]:
        """Scrape trending content from all sources"""
        logger.info("Starting comprehensive trending scrape...")
        
        all_items = []
        
        # Run all scrapers concurrently
        tasks = [
            self.google_scraper.get_trending(),
            self.reddit_scraper.get_trending(),
            self.github_scraper.get_trending(),
            self.news_scraper.get_trending(),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, list):
                all_items.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Scraper error: {str(result)}")
        
        logger.info(f"Scraped {len(all_items)} items from all sources")
        return all_items
    
    async def enrich_with_full_content(self, items: List[Dict[str, Any]], max_items: int = 50) -> List[Dict[str, Any]]:
        """Enrich items with full content extraction"""
        logger.info(f"Starting content enrichment for up to {max_items} items...")
        enriched_items = []
        
        for i, item in enumerate(items[:max_items]):
            try:
                url = item.get('url')
                logger.debug(f"Enriching item {i+1}/{max_items}: {item.get('title')} from {url}")
                if url:
                    extracted = await self.content_extractor.extract_article_content(url)
                    
                    # Merge extracted content with item
                    item.update({
                        'full_content': extracted.get('full_content', item.get('description', '')),
                        'image_urls': extracted.get('images', []),
                    })
                
                enriched_items.append(item)
                
                # Add delay to avoid overwhelming servers
                if i % 10 == 0:
                    await asyncio.sleep(2)
            
            except Exception as e:
                logger.error(f"Error enriching item {item.get('title')}: {str(e)}")
                enriched_items.append(item)
        
        logger.info(f"Finished content enrichment. Total items processed: {len(enriched_items)}")
        return enriched_items
    
    async def close_all(self):
        """Close all scraper sessions"""
        await self.google_scraper.close()
        await self.reddit_scraper.close()
        await self.github_scraper.close()
        await self.news_scraper.close()