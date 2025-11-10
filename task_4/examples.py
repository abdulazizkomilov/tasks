"""
Advanced usage examples
"""
import asyncio
from config import ScraperConfig
from scraper import WebScraperService


async def example_custom_config():
    """Custom configuration bilan scraper"""
    config = ScraperConfig(
        max_concurrent_requests=20,
        timeout=15,
        retry_attempts=5,
        retry_delay=2.0,
        db_url="postgresql+asyncpg://user:password@localhost/scraper_db"
    )
    
    scraper = WebScraperService(config)
    await scraper.initialize()
    
    urls = [
        "https://example.com",
        "https://test.com",
    ]
    
    stats = await scraper.scrape_urls(urls, job_name="custom_config")
    print(f"Results: {stats}")
    
    await scraper.shutdown()


async def example_error_handling():
    """Error handling demonstration"""
    config = ScraperConfig()
    scraper = WebScraperService(config)
    
    try:
        await scraper.initialize()
        
        urls = [
            "https://invalid-url-that-doesnt-exist-12345.com",
            "https://example.com",
        ]
        
        # Exceptions ni handle qilish
        stats = await scraper.scrape_urls(urls)
        
    except asyncio.TimeoutError:
        print("Scraping timeout!")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await scraper.shutdown()


async def example_progressive_processing():
    """Juda ko'p URLs uchun progressive processing"""
    config = ScraperConfig(
        max_concurrent_requests=15,
        timeout=10,
    )
    
    scraper = WebScraperService(config)
    await scraper.initialize()
    
    # URL generator (file yoki API dan)
    def generate_urls(total: int):
        for i in range(total):
            yield f"https://example.com/page/{i}"
    
    urls = list(generate_urls(1000))
    
    # Chunks da scrape qilish (memory-efficient)
    chunk_size = 100
    for i in range(0, len(urls), chunk_size):
        chunk = urls[i:i + chunk_size]
        print(f"Processing chunk {i // chunk_size + 1}/{len(urls) // chunk_size + 1}")
        
        stats = await scraper.scrape_urls(
            chunk,
            job_name=f"chunk_{i // chunk_size + 1}"
        )
        print(f"Chunk stats: {stats}")
    
    await scraper.shutdown()


async def example_query_results():
    """Scraping results ni query qilish"""
    config = ScraperConfig()
    scraper = WebScraperService(config)
    
    await scraper.initialize()
    
    # Scrape (example)
    urls = ["https://example.com", "https://test.com"]
    await scraper.scrape_urls(urls)
    
    # Get results
    successful = await scraper.get_successful_pages(limit=10)
    print(f"Successful pages: {len(successful)}")
    
    for page in successful:
        print(f"Title: {page.title}")
        print(f"URL: {page.url}")
        print(f"Description: {page.meta_description}")
        print("---")
    
    await scraper.shutdown()


if __name__ == "__main__":
    # Qaysidir example ni run qilish
    asyncio.run(example_custom_config())
