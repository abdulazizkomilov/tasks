from dataclasses import dataclass


@dataclass
class ScraperConfig:
    """Web scraper konfiguratsiyasi"""
    max_concurrent_requests: int = 10
    timeout: int = 10
    retry_attempts: int = 3
    retry_delay: float = 1.0
    
    db_url: str = "sqlite:///scraper.db"
    
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    headers: dict = None
    
    log_level: str = "INFO"
    
    def __post_init__(self):
        if self.headers is None:
            self.headers = {
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }


def get_config() -> ScraperConfig:
    """Factory function - config object yaratish"""
    return ScraperConfig(
        max_concurrent_requests=10,
        timeout=10,
        retry_attempts=3,
        db_url="sqlite:///scraper.db"
    )
