import logging
from typing import Optional, List
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    AsyncEngine,
)
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from models import Base, ScrapedPage
from config import ScraperConfig
from datetime import datetime

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Database operatsiyalarni boshqarish - abstraction layer"""
    
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.engine: Optional[AsyncEngine] = None
        self.async_session = None
    
    async def initialize(self) -> None:
        """Database engine initialization"""
        db_url = self.config.db_url
        
        if "sqlite" in db_url:
            db_url = db_url.replace("sqlite://", "sqlite+aiosqlite://")
        
        logger.info(f"Connecting to database: {db_url}")
        self.engine = create_async_engine(
            db_url,
            echo=False,
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        
        self.async_session = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
        
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Database initialized successfully")
    
    async def close(self) -> None:
        """Connection yopish"""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connection closed")
    
    async def save_page(self, session: AsyncSession, page: ScrapedPage) -> ScrapedPage:
        """Scraped page saqlay (upsert)"""
        try:
            # First try to check if page exists
            existing = await session.execute(
                select(ScrapedPage).where(ScrapedPage.url == page.url)
            )
            existing_page = existing.scalar_one_or_none()

            if existing_page:
                # Update existing page
                existing_page.title = page.title
                existing_page.meta_description = page.meta_description
                existing_page.meta_keywords = page.meta_keywords
                existing_page.h1 = page.h1
                existing_page.page_text = page.page_text
                existing_page.status_code = page.status_code
                existing_page.content_length = page.content_length
                existing_page.charset = page.charset
                existing_page.retry_count = page.retry_count
                existing_page.success = page.success
                existing_page.error_message = page.error_message
                existing_page.scraped_at = datetime.utcnow()
                return existing_page
            else:
                # Try to insert new page
                session.add(page)
                return page
        except IntegrityError:
            # Race condition: page was inserted between our check and insert
            # Rollback and retry by fetching the existing page
            await session.rollback()
            logger.debug(f"Duplicate detected for {page.url}, updating existing record")

            existing = await session.execute(
                select(ScrapedPage).where(ScrapedPage.url == page.url)
            )
            existing_page = existing.scalar_one_or_none()

            if existing_page:
                # Update the existing page
                existing_page.title = page.title
                existing_page.meta_description = page.meta_description
                existing_page.meta_keywords = page.meta_keywords
                existing_page.h1 = page.h1
                existing_page.page_text = page.page_text
                existing_page.status_code = page.status_code
                existing_page.content_length = page.content_length
                existing_page.charset = page.charset
                existing_page.retry_count = page.retry_count
                existing_page.success = page.success
                existing_page.error_message = page.error_message
                existing_page.scraped_at = datetime.utcnow()
                return existing_page
            else:
                # This shouldn't happen, but handle it anyway
                logger.error(f"IntegrityError but page {page.url} not found")
                raise
        except Exception as e:
            logger.error(f"Error saving page {page.url}: {e}")
            await session.rollback()
            raise
    
    async def get_pages_by_status(
        self,
        session: AsyncSession,
        success: bool,
        limit: int = 100
    ) -> List[ScrapedPage]:
        """Status bo'yicha pages olish"""
        result = await session.execute(
            select(ScrapedPage)
            .where(ScrapedPage.success == success)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_stats(self, session: AsyncSession) -> dict:
        """Scraping statistikasi"""
        total = await session.execute(select(func.count(ScrapedPage.id)))
        total_count = total.scalar()

        successful = await session.execute(
            select(func.count(ScrapedPage.id)).where(ScrapedPage.success == True)
        )
        successful_count = successful.scalar()

        failed = await session.execute(
            select(func.count(ScrapedPage.id)).where(ScrapedPage.success == False)
        )
        failed_count = failed.scalar()

        return {
            "total_pages": total_count,
            "successful": successful_count,
            "failed": failed_count,
            "success_rate": (successful_count or 0) / (total_count or 1) * 100
        }
    
    def get_session(self):
        """Session factory"""
        return self.async_session()
