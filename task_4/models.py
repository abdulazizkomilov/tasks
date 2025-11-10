from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Integer, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class ScrapedPage(Base):
    """Web sahifasidan extracted data"""
    __tablename__ = "scraped_pages"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False, unique=True, index=True)
    title = Column(String(512), nullable=True)
    meta_description = Column(Text, nullable=True)
    meta_keywords = Column(Text, nullable=True)
    h1 = Column(String(512), nullable=True)
    page_text = Column(Text, nullable=True)
    status_code = Column(Integer, nullable=True)
    content_length = Column(Integer, nullable=True)
    charset = Column(String(50), nullable=True)
    
    scraped_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    retry_count = Column(Integer, default=0)
    success = Column(Boolean, default=False, index=True)
    error_message = Column(Text, nullable=True)
    
    __table_args__ = (
        Index("idx_success_scraped_at", "success", "scraped_at"),
        Index("idx_url_hash", "url"),
    )
    
    def __repr__(self):
        return f"<ScrapedPage(url={self.url}, title={self.title}, success={self.success})>"


class ScrapingJob(Base):
    """Scraping job tracking"""
    __tablename__ = "scraping_jobs"
    
    id = Column(Integer, primary_key=True)
    job_name = Column(String(255), nullable=False)
    total_urls = Column(Integer, nullable=False)
    successful_scrapes = Column(Integer, default=0)
    failed_scrapes = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="RUNNING")
    
    def __repr__(self):
        return f"<ScrapingJob(name={self.job_name}, status={self.status})>"
