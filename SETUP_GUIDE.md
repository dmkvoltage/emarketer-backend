# Trending Content Aggregator - Complete Setup Guide

## 🚀 Quick Start with Docker (Recommended)

### Prerequisites
- Docker & Docker Compose installed
- Git

### Installation Steps

1. **Clone/Setup Project**
```bash
# Navigate to your backend directory
cd backend

# Create trending app
python manage.py startapp trending
```

2. **Copy all provided files to their respective locations** according to the file structure shown below.

3. **Create Environment File**
```bash
cp .env.example .env
# Edit .env with your configuration
nano .env
```

4. **Build and Start Services**
```bash
# Build Docker images
docker-compose build

# Start all services
docker-compose up -d

# Check service status
docker-compose ps
```

5. **Initialize Database**
```bash
# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Initialize categories and sources
docker-compose exec web python manage.py init_trending

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput
```

6. **Access the Application**
- API Documentation (Swagger): http://localhost:8000/swagger/
- Admin Panel: http://localhost:8000/admin/
- API Endpoints: http://localhost:8000/api/trending/
- Celery Flower (Task Monitor): http://localhost:5555/

---

## 💻 Manual Installation (Without Docker)

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis 6+

### Step 1: Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install python3-pip python3-venv postgresql postgresql-contrib redis-server
```

**macOS:**
```bash
brew install python postgresql redis
```

### Step 2: Setup Database

```bash
# Start PostgreSQL
sudo service postgresql start

# Create database and user
sudo -u postgres psql

CREATE DATABASE trending_db;
CREATE USER postgres WITH PASSWORD 'postgres';
ALTER ROLE postgres SET client_encoding TO 'utf8';
ALTER ROLE postgres SET default_transaction_isolation TO 'read committed';
ALTER ROLE postgres SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE trending_db TO postgres;
\q
```

### Step 3: Setup Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# OR
venv\Scripts\activate  # Windows

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### Step 4: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit with your settings
nano .env
```

### Step 5: Initialize Django Application

```bash
# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Initialize trending data
python manage.py init_trending

# Collect static files
python manage.py collectstatic --noinput

# Create required directories
mkdir -p logs media/trending/reports media/trending/daily_reports
```

### Step 6: Start Services

**Terminal 1 - Django Server:**
```bash
python manage.py runserver 0.0.0.0:8000
```

**Terminal 2 - Redis:**
```bash
redis-server
```

**Terminal 3 - Celery Worker:**
```bash
celery -A backend worker --loglevel=info --concurrency=4
```

**Terminal 4 - Celery Beat (Scheduler):**
```bash
celery -A backend beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

**Terminal 5 - Flower (Optional - Task Monitoring):**
```bash
celery -A backend flower --port=5555
```

---

## 📁 Project Structure

```
backend/
├── backend/
│   ├── __init__.py          # Celery app initialization
│   ├── settings.py          # Django settings (updated)
│   ├── urls.py              # Main URL configuration
│   ├── celery.py            # Celery configuration
│   └── wsgi.py
├── trending/
│   ├── __init__.py
│   ├── models.py            # Database models
│   ├── serializers.py       # DRF serializers
│   ├── views.py             # API views
│   ├── urls.py              # App URLs
│   ├── admin.py             # Django admin configuration
│   ├── tasks.py             # Celery tasks
│   ├── scrapers.py          # Web scraping logic
│   ├── pdf_generator.py     # PDF report generation
│   ├── management/
│   │   └── commands/
│   │       └── init_trending.py  # Initialization command
│   └── migrations/
├── logs/                    # Application logs
├── media/                   # Uploaded files & generated PDFs
├── static/                  # Static files
├── staticfiles/             # Collected static files
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables
├── .env.example             # Environment template
├── Dockerfile               # Docker configuration
├── docker-compose.yml       # Docker Compose configuration
└── manage.py
```

---

## 🔑 API Keys Setup

### Required API Keys

1. **NewsAPI** (Free tier available)
   - Sign up: https://newsapi.org/register
   - Add to `.env`: `NEWSAPI_KEY=your_key_here`

2. **Reddit API** (Free)
   - Create app: https://www.reddit.com/prefs/apps
   - Add to `.env`:
     ```
     REDDIT_CLIENT_ID=your_client_id
     REDDIT_CLIENT_SECRET=your_client_secret
     ```

3. **YouTube Data API** (Free with quota)
   - Get key: https://console.cloud.google.com/
   - Add to `.env`: `YOUTUBE_API_KEY=your_key_here`

4. **Twitter/X API** (Optional - paid)
   - Developer portal: https://developer.twitter.com/
   - Add credentials to `.env`

---

## 🧪 Testing the System

### 1. Test API Endpoints

Visit Swagger UI: http://localhost:8000/swagger/

### 2. Test Scrapers Manually

```bash
# Via Django shell
python manage.py shell

>>> from trending.tasks import test_scrapers
>>> test_scrapers()
```

### 3. Trigger Manual Scrape

```bash
# Via API (POST request)
curl -X POST http://localhost:8000/api/trending/admin/trigger-scrape/

# Via Django shell
python manage.py shell
>>> from trending.tasks import scrape_trending_content
>>> scrape_trending_content.delay()
```

### 4. Generate Test PDFs

```bash
python manage.py shell
>>> from trending.tasks import generate_daily_pdfs
>>> generate_daily_pdfs.delay()
```

---

## 📊 API Endpoints Overview

### Trending Items
- `GET /api/trending/items/` - List all trending items
- `GET /api/trending/items/{id}/` - Get item details
- `GET /api/trending/items/{id}/download/` - Download item PDF
- `GET /api/trending/items/daily/?date=YYYY-MM-DD&category=tech` - Get daily items
- `GET /api/trending/items/stats/` - Get statistics

### Daily Reports
- `GET /api/trending/reports/` - List all daily reports
- `GET /api/trending/reports/{id}/` - Get report details
- `GET /api/trending/reports/{id}/download/` - Download report PDF

### Categories & Sources
- `GET /api/trending/categories/` - List categories
- `GET /api/trending/sources/` - List sources

### Logs & Monitoring
- `GET /api/trending/logs/` - Scraping logs
- `GET /api/trending/logs/latest/` - Latest log

### Admin Actions
- `POST /api/trending/admin/trigger-scrape/` - Manual scrape
- `POST /api/trending/admin/generate-pdfs/` - Generate PDFs

---

## ⚙️ Configuration

### Celery Beat Schedule

Edit `backend/celery.py` to adjust scraping schedule:

```python
# Daily at midnight
'schedule': crontab(hour=0, minute=0)

# Every 6 hours
'schedule': crontab(minute=0, hour='*/6')

# Every hour
'schedule': crontab(minute=0)
```

### Rate Limiting

Edit `trending/scrapers.py`:

```python
RateLimiter(max_requests_per_minute=30)  # Adjust as needed
```

---

## 🐛 Troubleshooting

### Celery tasks not running
```bash
# Check Celery worker status
celery -A backend inspect active

# Check Celery Beat scheduler
celery -A backend inspect scheduled

# View Flower dashboard
# Visit: http://localhost:5555
```

### Database connection issues
```bash
# Test PostgreSQL connection
psql -U postgres -d trending_db -h localhost

# Check Django database settings
python manage.py dbshell
```

### Redis connection issues
```bash
# Test Redis
redis-cli ping
# Should return: PONG

# Check Redis connection in Django
python manage.py shell
>>> from django.core.cache import cache
>>> cache.set('test', 'value')
>>> cache.get('test')
```

### PDF generation issues
```bash
# Check reportlab installation
pip install --force-reinstall reportlab

# Check media directory permissions
chmod -R 755 media/
```

---

## 📈 Monitoring & Logs

### View Logs

```bash
# Django logs
tail -f logs/django.log

# Celery logs
tail -f logs/celery.log

# Docker logs
docker-compose logs -f web
docker-compose logs -f celery_worker
```

### Celery Flower Dashboard

Access at: http://localhost:5555

Features:
- Active tasks
- Task history
- Worker status
- Task statistics

---

## 🚀 Production Deployment

### Using Docker

```bash
# Build for production
docker-compose -f docker-compose.prod.yml build

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Scale workers
docker-compose -f docker-compose.prod.yml up -d --scale celery_worker=4
```

### Environment Variables for Production

Update `.env`:
```bash
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
SECRET_KEY=<generate-strong-secret-key>
```

### Security Checklist
- [ ] Change SECRET_KEY
- [ ] Set DEBUG=False
- [ ] Configure ALLOWED_HOSTS
- [ ] Setup HTTPS/SSL
- [ ] Configure firewall
- [ ] Setup backup system
- [ ] Enable security middleware
- [ ] Configure CORS properly
- [ ] Use strong database passwords
- [ ] Setup monitoring (Sentry)

---

## 📚 Additional Resources

- Django Documentation: https://docs.djangoproject.com/
- DRF Documentation: https://www.django-rest-framework.org/
- Celery Documentation: https://docs.celeryproject.org/
- Docker Documentation: https://docs.docker.com/

---

## 🤝 Support

For issues and questions:
1. Check logs first
2. Review this setup guide
3. Check API documentation at /swagger/
4. Review admin panel at /admin/

---

## ✅ Success Checklist

- [ ] All services running (Django, PostgreSQL, Redis, Celery)
- [ ] Migrations applied
- [ ] Superuser created
- [ ] Categories and sources initialized
- [ ] API accessible at /swagger/
- [ ] Admin panel accessible
- [ ] Test scraper runs successfully
- [ ] Celery Beat scheduler active
- [ ] PDF generation working
- [ ] Logs directory created and writable