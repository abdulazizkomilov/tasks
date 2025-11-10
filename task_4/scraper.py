import asyncio
import logging

from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from config import ScraperConfig
from database import DatabaseManager
from http_client import HTTPClient
from parser import HTMLParser
from models import ScrapedPage, ScrapingJob

logger = logging.getLogger(__name__)


class WebScraperService:
    """Main scraper service"""
    
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.db_manager = DatabaseManager(config)
        self.http_client = HTTPClient(config)
        self.parser = HTMLParser()
        self.job: Optional[ScrapingJob] = None
    
    async def initialize(self) -> None:
        """Initialize all components"""
        await self.db_manager.initialize()
        await self.http_client.initialize()
        logger.info("Web Scraper Service initialized")
    
    async def shutdown(self) -> None:
        """Graceful shutdown"""
        await self.http_client.close()
        await self.db_manager.close()
        logger.info("Web Scraper Service shut down")
    
    async def scrape_urls(self, urls: List[str], job_name: str = "default") -> dict:
        """
        URLs ni scrape qilish - batch processing
        """
        logger.info(f"Starting to scrape {len(urls)} URLs")

        job_session = self.db_manager.get_session()

        try:
            self.job = ScrapingJob(
                job_name=job_name,
                total_urls=len(urls),
            )
            job_session.add(self.job)
            await job_session.commit()

            batch_size = self.config.max_concurrent_requests * 10

            for i in range(0, len(urls), batch_size):
                batch = urls[i:i + batch_size]
                logger.info(f"Processing batch {i // batch_size + 1}, {len(batch)} URLs")

                tasks = [
                    self._scrape_single_url(url)
                    for url in batch
                ]

                results = await asyncio.gather(*tasks, return_exceptions=True)

                # Count results
                for result in results:
                    if isinstance(result, Exception):
                        logger.debug(f"Task failed with exception: {result}")

            self.job.status = "COMPLETED"
            self.job.completed_at = datetime.utcnow()
            await job_session.commit()

            stats = await self.db_manager.get_stats(job_session)
            logger.info(f"Scraping completed. Stats: {stats}")

            return stats

        except Exception as e:
            logger.error(f"Scraping error: {e}")
            if self.job:
                self.job.status = "FAILED"
                await job_session.commit()
            raise
        finally:
            await job_session.close()
    
    async def _scrape_single_url(self, url: str) -> None:
        """Single URL ni scrape qilish"""
        session = self.db_manager.get_session()
        try:
            status_code, content, charset, content_length = await self.http_client.fetch(url)

            metadata = self.parser.parse_metadata(content, url)

            page = ScrapedPage(
                url=url,
                title=metadata.get("title"),
                meta_description=metadata.get("meta_description"),
                meta_keywords=metadata.get("meta_keywords"),
                h1=metadata.get("h1"),
                page_text=metadata.get("page_text"),
                status_code=status_code,
                content_length=content_length,
                charset=charset,
                success=status_code == 200,
                retry_count=0,
            )

            try:
                await self.db_manager.save_page(session, page)
                await session.commit()
            except Exception as db_error:
                # IntegrityError should have been handled in save_page
                # If we still get an error here, log and continue
                logger.debug(f"DB operation completed with note for {url}: {db_error}")

            if status_code == 200:
                self.job.successful_scrapes += 1
                logger.debug(f"✓ Scraped: {url}")
            else:
                self.job.failed_scrapes += 1
                page.error_message = f"HTTP {status_code}"
                logger.warning(f"✗ Failed: {url} - Status {status_code}")

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")

            try:
                page = ScrapedPage(
                    url=url,
                    success=False,
                    error_message=str(e),
                    retry_count=0,
                )
                await self.db_manager.save_page(session, page)
                await session.commit()
                self.job.failed_scrapes += 1
            except Exception as save_error:
                logger.debug(f"Could not save error for {url}: {save_error}")
        finally:
            await session.close()
    
    async def get_successful_pages(self, limit: int = 100) -> List[ScrapedPage]:
        """Muvaffaqiyatli scraped pages olish"""
        session = self.db_manager.get_session()
        try:
            return await self.db_manager.get_pages_by_status(session, True, limit)
        finally:
            await session.close()
    
    async def get_failed_pages(self, limit: int = 100) -> List[ScrapedPage]:
        """Failed pages olish"""
        session = self.db_manager.get_session()
        try:
            return await self.db_manager.get_pages_by_status(session, False, limit)
        finally:
            await session.close()
