import asyncio
import logging
import aiohttp

from typing import Optional, Tuple
from aiohttp import ClientSession, ClientError, TCPConnector

logger = logging.getLogger(__name__)


class RetryStrategy:
    """Retry logic - strategy pattern"""
    
    def __init__(self, max_attempts: int = 3, base_delay: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
    
    def get_delay(self, attempt: int) -> float:
        """Exponential backoff: 1s, 2s, 4s, 8s..."""
        return self.base_delay * (2 ** attempt)
    
    def should_retry(self, attempt: int, status_code: Optional[int]) -> bool:
        """Retry qilish kerakmi?"""
        if attempt >= self.max_attempts:
            return False
        
        if status_code is None:
            return True
        
        return status_code in [429, 500, 502, 503, 504]


class HTTPClient:
    """Async HTTP client - concurrency limiters bilan"""
    
    def __init__(self, config, retry_strategy: Optional[RetryStrategy] = None):
        self.config = config
        self.retry_strategy = retry_strategy or RetryStrategy(
            max_attempts=config.retry_attempts,
            base_delay=config.retry_delay
        )
        self.semaphore = asyncio.Semaphore(config.max_concurrent_requests)
        self.session: Optional[ClientSession] = None
    
    async def initialize(self) -> None:
        """Client initialize qilish"""
        connector = TCPConnector(
            limit_per_host=self.config.max_concurrent_requests // 2,
            limit=self.config.max_concurrent_requests,
            ttl_dns_cache=300,
        )
        
        self.session = ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=self.config.timeout),
            headers=self.config.headers,
        )
        logger.info("HTTP Client initialized")
    
    async def close(self) -> None:
        """Client yopish"""
        if self.session:
            await self.session.close()
            logger.info("HTTP Client closed")
    
    async def fetch(self, url: str) -> Tuple[int, str, Optional[str], int]:
        """
        URL fetch qilish - retry logic bilan
        Returns: (status_code, content, charset, content_length)
        """
        attempt = 0
        
        while attempt < self.retry_strategy.max_attempts:
            try:
                async with self.semaphore:
                    return await self._fetch_attempt(url, attempt)
            except asyncio.TimeoutError:
                logger.warning(f"Timeout for {url} (attempt {attempt + 1})")
                attempt += 1
                if attempt < self.retry_strategy.max_attempts:
                    delay = self.retry_strategy.get_delay(attempt - 1)
                    await asyncio.sleep(delay)
            except ClientError as e:
                logger.warning(f"Client error for {url}: {e} (attempt {attempt + 1})")
                attempt += 1
                if attempt < self.retry_strategy.max_attempts:
                    delay = self.retry_strategy.get_delay(attempt - 1)
                    await asyncio.sleep(delay)
            except Exception as e:
                logger.error(f"Unexpected error for {url}: {e}")
                return 0, "", None, 0
        
        logger.error(f"Failed to fetch {url} after {attempt} attempts")
        return 0, "", None, 0
    
    async def _fetch_attempt(self, url: str, attempt: int) -> Tuple[int, str, Optional[str], int]:
        """Single fetch attempt"""
        async with self.session.get(
            url,
            allow_redirects=True,
            ssl=False,
        ) as response:
            status_code = response.status
            content = await response.text(errors='ignore')
            charset = response.charset
            content_length = len(content.encode('utf-8'))
            
            if not self.retry_strategy.should_retry(attempt, status_code):
                logger.info(f"Fetched {url} - Status: {status_code}")
                return status_code, content, charset, content_length
            
            raise ClientError(f"Status {status_code}")
