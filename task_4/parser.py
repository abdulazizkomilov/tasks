import logging
from typing import Optional, Dict
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class HTMLParser:
    """HTML content parsing"""
    
    @staticmethod
    def parse_metadata(html_content: str, url: str) -> Dict[str, Optional[str]]:
        """HTML dan metadata extract qilish"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            title = None
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)
            
            meta_desc = None
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag:
                meta_desc = desc_tag.get('content', '').strip()
            
            meta_keywords = None
            keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
            if keywords_tag:
                meta_keywords = keywords_tag.get('content', '').strip()
            
            h1 = None
            h1_tag = soup.find('h1')
            if h1_tag:
                h1 = h1_tag.get_text(strip=True)
            
            page_text = HTMLParser._extract_text(soup)
            
            return {
                "title": title,
                "meta_description": meta_desc,
                "meta_keywords": meta_keywords,
                "h1": h1,
                "page_text": page_text,
            }
        except Exception as e:
            logger.error(f"Error parsing HTML from {url}: {e}")
            return {
                "title": None,
                "meta_description": None,
                "meta_keywords": None,
                "h1": None,
                "page_text": None,
            }
    
    @staticmethod
    def _extract_text(soup: BeautifulSoup, max_length: int = 5000) -> Optional[str]:
        """Main text content ni extract qilish"""
        for tag in soup(['script', 'style', 'meta', 'link', 'noscript']):
            tag.decompose()
        
        text = soup.get_text(separator=' ', strip=True)
        text = ' '.join(text.split())
        
        return text[:max_length] if text else None
    
    @staticmethod
    def get_charset(soup: BeautifulSoup) -> Optional[str]:
        """HTML charset ni aniqlash"""
        charset_meta = soup.find('meta', attrs={'charset': True})
        if charset_meta:
            return charset_meta.get('charset')
        
        content_type = soup.find('meta', attrs={'http-equiv': 'Content-Type'})
        if content_type:
            content = content_type.get('content', '')
            if 'charset=' in content:
                return content.split('charset=')[1].split(';')[0].strip()
        
        return None
