import pytest
from config import ScraperConfig, get_config
from http_client import RetryStrategy, HTTPClient
from parser import HTMLParser
from models import ScrapedPage


class TestRetryStrategy:
    """Retry strategy tests"""
    
    def test_exponential_backoff(self):
        strategy = RetryStrategy(max_attempts=5, base_delay=1.0)
        
        assert strategy.get_delay(0) == 1.0
        assert strategy.get_delay(1) == 2.0
        assert strategy.get_delay(2) == 4.0
        assert strategy.get_delay(3) == 8.0
    
    def test_should_retry_max_attempts(self):
        strategy = RetryStrategy(max_attempts=3)
        
        assert strategy.should_retry(2, 500) == True
        assert strategy.should_retry(3, 500) == False
    
    def test_should_retry_status_codes(self):
        strategy = RetryStrategy(max_attempts=5)
        
        assert strategy.should_retry(0, 500) == True
        assert strategy.should_retry(0, 502) == True
        assert strategy.should_retry(0, 429) == True
        
        assert strategy.should_retry(0, 404) == False
        assert strategy.should_retry(0, 403) == False
        
        assert strategy.should_retry(0, 200) == False


class TestHTMLParser:
    """HTML parser tests"""
    
    def test_parse_metadata_complete(self):
        html = """
        <html>
            <head>
                <title>Test Page</title>
                <meta name="description" content="Test description">
                <meta name="keywords" content="test, keywords">
            </head>
            <body>
                <h1>Main Heading</h1>
                <p>Some content here</p>
            </body>
        </html>
        """
        
        result = HTMLParser.parse_metadata(html, "https://example.com")
        
        assert result["title"] == "Test Page"
        assert result["meta_description"] == "Test description"
        assert result["meta_keywords"] == "test, keywords"
        assert result["h1"] == "Main Heading"
        assert "Some content here" in result["page_text"]
    
    def test_parse_metadata_missing_tags(self):
        html = "<html><body><h1>Only H1</h1></body></html>"
        
        result = HTMLParser.parse_metadata(html, "https://example.com")
        
        assert result["title"] is None
        assert result["meta_description"] is None
        assert result["h1"] == "Only H1"
    
    def test_extract_text_cleanup(self):
        html = """
        <html>
            <head><script>var x = 1;</script></head>
            <body>
                <p>Text 1</p>
                <p>Text 2</p>
                <script>alert('xss')</script>
            </body>
        </html>
        """
        
        result = HTMLParser.parse_metadata(html, "https://example.com")
        text = result["page_text"]
        
        assert "var x = 1" not in text
        assert "alert" not in text
        
        assert "Text 1" in text
        assert "Text 2" in text


class TestScraperConfig:
    """Configuration tests"""
    
    def test_default_config(self):
        config = get_config()
        
        assert config.max_concurrent_requests == 10
        assert config.timeout == 10
        assert config.retry_attempts == 3
        assert "User-Agent" in config.headers
    
    def test_custom_config(self):
        config = ScraperConfig(
            max_concurrent_requests=20,
            timeout=15,
            db_url="postgresql+asyncpg://localhost/test"
        )
        
        assert config.max_concurrent_requests == 20
        assert config.timeout == 15
        assert "postgresql" in config.db_url


class TestScrapedPageModel:
    """Database model tests"""
    
    def test_page_creation(self):
        page = ScrapedPage(
            url="https://example.com",
            title="Test",
            status_code=200,
            success=True
        )
        
        assert page.url == "https://example.com"
        assert page.title == "Test"
        assert page.success is True
        assert page.retry_count == 0
    
    def test_page_repr(self):
        page = ScrapedPage(url="https://test.com", title="Test", success=True)
        repr_str = repr(page)
        
        assert "ScrapedPage" in repr_str
        assert "https://test.com" in repr_str


@pytest.mark.asyncio
async def test_http_client_initialization():
    config = ScraperConfig()
    client = HTTPClient(config)
    
    await client.initialize()
    assert client.session is not None
    
    await client.close()


@pytest.mark.asyncio
async def test_retry_strategy_integration():
    strategy = RetryStrategy(max_attempts=3, base_delay=0.1)
    config = ScraperConfig()
    config.retry_attempts = 3
    config.retry_delay = 0.1
    
    client = HTTPClient(config, strategy)
    
    assert client.semaphore is not None
    assert client.semaphore._value == config.max_concurrent_requests


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
