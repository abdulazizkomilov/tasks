import asyncio
import logging
from config import get_config
from scraper import WebScraperService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


SAMPLE_URLS = [
    "https://example.com",
    "https://python.org",
    "https://github.com",
    "https://stackoverflow.com",
    "https://wikipedia.org",
] * 200


async def main():
    """Main function"""
    config = get_config()
    scraper = WebScraperService(config)
    
    try:
        await scraper.initialize()
        
        stats = await scraper.scrape_urls(
            urls=SAMPLE_URLS,
            job_name="production_scrape"
        )
        
        print("\n" + "="*50)
        print("SCRAPING STATISTICS")
        print("="*50)
        print(f"Total pages: {stats['total_pages']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")
        print(f"Success rate: {stats['success_rate']:.2f}%")
        print("="*50 + "\n")
        
        successful = await scraper.get_successful_pages(limit=5)
        if successful:
            print("TOP 5 SUCCESSFUL SCRAPES:")
            for page in successful:
                print(f"  • {page.url}")
                print(f"    Title: {page.title}")
                print(f"    Status: {page.status_code}")
                print()
        
        failed = await scraper.get_failed_pages(limit=5)
        if failed:
            print("TOP 5 FAILED SCRAPES:")
            for page in failed:
                print(f"  • {page.url}")
                print(f"    Error: {page.error_message}")
                print()
    
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
    
    finally:
        await scraper.shutdown()


async def scrape_from_file(file_path: str, batch_size: int = 100):
    """File dan URLs o'qib scraping"""
    config = get_config()
    scraper = WebScraperService(config)
    
    try:
        await scraper.initialize()
        
        with open(file_path, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]
        
        logger.info(f"Loaded {len(urls)} URLs from {file_path}")
        
        stats = await scraper.scrape_urls(
            urls=urls,
            job_name=f"batch_from_{file_path}"
        )
        
        print(f"Scraping completed: {stats}")
    
    finally:
        await scraper.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
    
    # asyncio.run(scrape_from_file("urls.txt"))
