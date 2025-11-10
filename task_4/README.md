## Async Web Scraper - Production Ready

Professional-level async web scraper

### Architecture (Clean Code)

```
┌─────────────────────────────────────────────────────────────┐
│                        main.py                              │
│                   (Entry Point)                             │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────▼──────────────┐
        │  WebScraperService        │  (High-level orchestration)
        │  (Business Logic)         │
        └────────┬───────┬──────────┘
                 │       │
      ┌──────────▼──┐  ┌─▼───────────────┐
      │ HTTPClient  │  │ DatabaseManager │  
      │ (Networking)│  │  (Persistence) │
      └─────────────┘  └────────┬────────┘
                                │
                    ┌───────────▼──────────┐
                    │  SQLAlchemy ORM      │
                    │  (Database Layer)    │
                    └──────────────────────┘
```

### Key Features

✅ **Concurrency Control**
- Semaphore bilan max concurrent requests
- TCPConnector limiting per-host
- Batch processing

✅ **Retry Logic**
- Exponential backoff strategy
- Specific HTTP status codes uchun retry
- Configurable retry attempts

✅ **Database**
- Async SQLAlchemy ORM
- SQLite va PostgreSQL support
- Upsert logic (duplicate URL handling)
- Indexed queries for performance

✅ **HTML Parsing**
- BeautifulSoup bilan metadata extraction
- Title, description, keywords, H1
- Main text content extraction
- Charset detection

✅ **Error Handling**
- Graceful error handling
- Detailed logging
- Try-finally patterns

✅ **Monitoring**
- Job tracking
- Success/failure statistics
- Detailed logging

### Installation

```bash
pip install -r requirements.txt
```

### Usage

**Basic Example:**
```python
import asyncio
from config import get_config
from scraper import WebScraperService

async def main():
    config = get_config()
    scraper = WebScraperService(config)
    
    await scraper.initialize()
    
    urls = ["https://example.com", "https://test.com"]
    stats = await scraper.scrape_urls(urls)
    
    print(stats)  # {"total_pages": 2, "successful": 2, "failed": 0, ...}
    
    await scraper.shutdown()

asyncio.run(main())
```

**PostgreSQL bilan:**
```python
config = ScraperConfig(
    db_url="postgresql+asyncpg://user:pass@localhost/scraper"
)
scraper = WebScraperService(config)
```

**Custom Concurrency:**
```python
config = ScraperConfig(
    max_concurrent_requests=50,  # Default: 10
    timeout=20,  # Default: 10
    retry_attempts=5,  # Default: 3
)
```

### Configuration Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `max_concurrent_requests` | 10 | Maximum parallel requests |
| `timeout` | 10 | Request timeout (seconds) |
| `retry_attempts` | 3 | Retry attempts |
| `retry_delay` | 1.0 | Backoff delay (seconds) |
| `db_url` | sqlite | Database URL |
| `user_agent` | Modern UA | Custom User-Agent |

### Database Schema

**scraped_pages table:**
- url (unique index)
- title, meta_description, meta_keywords
- h1, page_text
- status_code, content_length, charset
- scraped_at, retry_count, success, error_message

**scraping_jobs table:**
- job_name, total_urls
- successful_scrapes, failed_scrapes
- started_at, completed_at, status

### Performance Tips

1. **Increase Concurrency** - Server capacity based on tuning
2. **Batch Large Requests** - 10K+ URLs ni batch lar ga bo'lish
3. **Use PostgreSQL** - Large datasets uchun
4. **Adjust Timeouts** - Network conditions based on
5. **Monitor Logs** - Performance bottlenecks identify qilish

### Error Handling

```python
try:
    stats = await scraper.scrape_urls(urls)
except asyncio.TimeoutError:
    print("Scraping timeout")
except Exception as e:
    print(f"Error: {e}")
finally:
    await scraper.shutdown()
```

### Testing Example

```python
# Unit test structure
import pytest

@pytest.mark.asyncio
async def test_scraper_initialization():
    scraper = WebScraperService(get_config())
    await scraper.initialize()
    assert scraper.http_client.session is not None
    await scraper.shutdown()
```

### Production Deployment

1. **Environment variables:**
   ```bash
   export SCRAPER_DB_URL="postgresql+asyncpg://user:pass@db/scraper"
   export SCRAPER_MAX_CONCURRENT=50
   export SCRAPER_TIMEOUT=20
   ```

2. **Logging to file:**
   ```python
   logging.basicConfig(
       level=logging.INFO,
       handlers=[
           logging.FileHandler('scraper.log'),
           logging.StreamHandler()
       ]
   )
   ```

3. **Docker deployment** - requirements.txt based image
4. **Kubernetes** - CronJob uchun
