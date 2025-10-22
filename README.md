# 🌍 Trending Content Aggregator System

> An intelligent, automated web-scraping and aggregation system that collects trending content from across the internet daily, processes it, and generates comprehensive PDF reports.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Django](https://img.shields.io/badge/Django-4.2+-green.svg)
![Celery](https://img.shields.io/badge/Celery-5.3+-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## ✨ Features

### 🤖 Automated Daily Scraping
- **Scheduled Execution**: Runs automatically every midnight via Celery Beat
- **Multi-Source Aggregation**: Collects from 25+ sources including:
  - News: CNN, BBC, Reuters, Al Jazeera, The Guardian
  - Tech: GitHub Trending, TechCrunch, Hacker News, Product Hunt
  - Business: Bloomberg, Forbes, Yahoo Finance
  - Social: Reddit, Twitter/X, YouTube Trending
  - Entertainment, Science, Sports, and more

### 📊 Comprehensive Data Collection
- **Full Content Extraction**: Complete articles, not just headlines
- **Multimedia Support**: Images, videos, thumbnails
- **Metadata Capture**: Authors, dates, sources, tags
- **Engagement Metrics**: Scores, views, comments

### 📄 PDF Report Generation
- **Categorized Reports**: Organized by topic (Tech, Business, News, etc.)
- **Professional Formatting**: Clean, readable layouts
- **Daily Compilation**: All trends in one comprehensive document
- **Table of Contents**: Easy navigation

### 🔍 Powerful REST API
- **Advanced Filtering**: By date, category, source, keywords
- **Full-Text Search**: Search across all content
- **Pagination**: Efficient data retrieval
- **OpenAPI/Swagger**: Interactive API documentation

### 📈 Real-time Monitoring
- **Celery Flower**: Task monitoring dashboard
- **Execution Logs**: Detailed scraping history
- **Statistics Dashboard**: Trending metrics and insights
- **Admin Panel**: Complete system management

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Django Web Application                   │
│                 (REST API + Admin Interface)                 │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
┌──────────────┐  ┌──────────┐  ┌───────────────┐
│  PostgreSQL  │  │  Redis   │  │ Celery Worker │
│   Database   │  │  Broker  │  │   (4 Tasks)   │
└──────────────┘  └──────────┘  └───────────────┘
                                        │
                         ┌──────────────┼──────────────┐
                         │              │              │
                         ▼              ▼              ▼
                  ┌────────────┐ ┌───────────┐ ┌────────────┐
                  │   Scrapers │ │    PDF    │ │  Celery    │
                  │ (Async I/O)│ │ Generator │ │    Beat    │
                  └────────────┘ └───────────┘ └────────────┘
```

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone project files and setup
cp .env.example .env

# Edit .env with your API keys
nano .env

# Start all services
docker-compose up -d

# Initialize system
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py init_trending

# Access the application
# API: http://localhost:8000/swagger/
# Admin: http://localhost:8000/admin/
# Flower: http://localhost:5555/
```

### Option 2: Manual Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup database
createdb trending_db

# Run migrations
python manage.py migrate

# Initialize system
python manage.py createsuperuser
python manage.py init_trending

# Start services (separate terminals)
python manage.py runserver                    # Django
redis-server                                   # Redis
celery -A backend worker --loglevel=info      # Celery Worker
celery -A backend beat --loglevel=info        # Celery Beat
```

---

## 📡 API Endpoints

### Trending Items
```http
GET    /api/trending/items/                    # List all items
GET    /api/trending/items/{id}/               # Item details
GET    /api/trending/items/{id}/download/      # Download PDF
GET    /api/trending/items/daily/              # Daily items
       ?date=2025-01-15&category=technology
GET    /api/trending/items/stats/              # Statistics
```

### Daily Reports
```http
GET    /api/trending/reports/                  # List all reports
GET    /api/trending/reports/{id}/             # Report details
GET    /api/trending/reports/{id}/download/    # Download PDF
```

### Categories & Sources
```http
GET    /api/trending/categories/               # All categories
GET    /api/trending/sources/                  # All sources
```

### Admin Actions
```http
POST   /api/trending/admin/trigger-scrape/     # Manual scrape
POST   /api/trending/admin/generate-pdfs/      # Generate PDFs
```

### Example API Calls

```bash
# Get today's tech trends
curl http://localhost:8000/api/trending/items/daily/?date=2025-01-15&category=technology

# Search for specific topics
curl http://localhost:8000/api/trending/items/?search=artificial+intelligence

# Get trending statistics
curl http://localhost:8000/api/trending/items/stats/

# Trigger manual scrape
curl -X POST http://localhost:8000/api/trending/admin/trigger-scrape/
```

---

## 🔧 Configuration

### Environment Variables

```bash
# Django
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=trending_db
DB_USER=postgres
DB_PASSWORD=postgres

# API Keys (Get from respective platforms)
NEWSAPI_KEY=your_newsapi_key
YOUTUBE_API_KEY=your_youtube_key
REDDIT_CLIENT_ID=your_reddit_id
REDDIT_CLIENT_SECRET=your_reddit_secret
```

### Scraping Schedule

Edit `backend/celery.py`:

```python
# Run daily at midnight
'schedule': crontab(hour=0, minute=0)

# Or every 6 hours
'schedule': crontab(minute=0, hour='*/6')
```

---

## 📊 Data Flow

1. **Scheduled Trigger**: Celery Beat activates scraping task at midnight
2. **Multi-Source Scraping**: Aggregator collects from all configured sources
3. **Content Extraction**: Full article content and metadata extracted
4. **Data Storage**: Items saved to PostgreSQL with categorization
5. **PDF Generation**: Reports compiled by category
6. **API Exposure**: Data accessible via REST API
7. **Cleanup**: Old reports automatically removed after 30 days

---

## 🎯 Use Cases

- **Market Research**: Track industry trends across multiple sources
- **Content Curation**: Automated news and content aggregation
- **Competitive Analysis**: Monitor competitor mentions and industry news
- **Research**: Academic and scientific trend tracking
- **Media Monitoring**: Track brand mentions and public sentiment
- **Investment Research**: Financial and business trend analysis

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | Django 4.2, Django REST Framework |
| **Database** | PostgreSQL 15 |
| **Task Queue** | Celery 5.3 + Redis |
| **Web Scraping** | BeautifulSoup, aiohttp, Requests |
| **PDF Generation** | ReportLab |
| **API Documentation** | drf-yasg (Swagger/OpenAPI) |
| **Containerization** | Docker, Docker Compose |
| **Monitoring** | Celery Flower |

---

## 📈 Performance

- **Concurrent Scraping**: Async I/O for parallel requests
- **Rate Limiting**: Configurable request throttling
- **Proxy Support**: Rotation to avoid bans
- **Retry Logic**: Automatic retry with exponential backoff
- **Caching**: Redis for frequently accessed data
- **Database Indexing**: Optimized queries for large datasets

---

## 🔒 Security Features

- ✅ User authentication & authorization
- ✅ CORS configuration
- ✅ Rate limiting on API endpoints
- ✅ SQL injection protection (Django ORM)
- ✅ XSS protection
- ✅ CSRF protection
- ✅ Secure password hashing
- ✅ Environment-based configuration

---

## 📚 Documentation

- **Setup Guide**: See [SETUP_GUIDE.md](SETUP_GUIDE.md)
- **API Documentation**: http://localhost:8000/swagger/
- **Admin Guide**: http://localhost:8000/admin/doc/
- **Architecture**: See diagrams above

---

## 🧪 Testing

```bash
# Run all tests
python manage.py test

# Test specific app
python manage.py test trending

# Test scrapers
python manage.py shell
>>> from trending.tasks import test_scrapers
>>> test_scrapers()

# Coverage report
pytest --cov=trending --cov-report=html
```

---

## 🚀 Production Deployment

### Docker Production

```bash
# Use production compose file
docker-compose -f docker-compose.prod.yml up -d

# Scale workers
docker-compose -f docker-compose.prod.yml up --scale celery_worker=8 -d
```

### Traditional Deployment

1. **Web Server**: Gunicorn + Nginx
2. **Database**: Managed PostgreSQL (AWS RDS, DigitalOcean)
3. **Cache**: Redis (ElastiCache, RedisLabs)
4. **Static Files**: S3 or CDN
5. **Monitoring**: Sentry, DataDog
6. **CI/CD**: GitHub Actions, GitLab CI

---

## 📝 Roadmap

- [ ] Support for more data sources (Instagram, LinkedIn, etc.)
- [ ] Natural Language Processing for sentiment analysis
- [ ] Machine Learning for trend prediction
- [ ] Real-time notifications via WebSocket
- [ ] GraphQL API support
- [ ] Mobile app (React Native)
- [ ] Custom webhook integrations
- [ ] Multi-language support
- [ ] Advanced analytics dashboard

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Authors

- **Your Name** - *Initial work* - [YourGitHub](https://github.com/yourusername)

---

## 🙏 Acknowledgments

- Django community for excellent documentation
- Celery team for robust task queue
- All open-source contributors

---

## 📞 Support

- **Documentation**: See [SETUP_GUIDE.md](SETUP_GUIDE.md)
- **Issues**: GitHub Issues
- **Email**: your-email@example.com

---

## ⭐ Star History

If you find this project useful, please consider giving it a star! ⭐

---

**Built with ❤️ using Django, Celery, and Python**