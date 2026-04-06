import requests
import time
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re
from typing import Dict, List, Optional


class BlogScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def extract_author(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """Extract author name from various meta tags and page elements."""
        selectors = [
            'meta[name="author"]',
            'meta[property="article:author"]',
            'meta[name="twitter:creator"]',
            '.author-name',
            '.author',
            '.byline',
            '.post-author',
            '[rel="author"]',
            '.entry-author'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                if element.name == 'meta':
                    return element.get('content', '').strip()
                else:
                    return element.get_text().strip()
        
        # Try to find author in text patterns
        text_patterns = [
            r'by\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'author:\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'written\s+by\s+([A-Z][a-z]+\s+[A-Z][a-z]+)'
        ]
        
        page_text = soup.get_text()
        for pattern in text_patterns:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def extract_publish_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract publication date from various meta tags and page elements."""
        selectors = [
            'meta[property="article:published_time"]',
            'meta[name="publish_date"]',
            'meta[name="date"]',
            'meta[property="article:published"]',
            '.publish-date',
            '.post-date',
            '.entry-date',
            '.date',
            'time[datetime]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                if element.name == 'meta':
                    date_str = element.get('content', '').strip()
                elif element.name == 'time':
                    date_str = element.get('datetime', '').strip() or element.get_text().strip()
                else:
                    date_str = element.get_text().strip()
                
                # Try to parse and standardize date
                try:
                    # Handle various date formats
                    date_formats = [
                        '%Y-%m-%dT%H:%M:%S%z',
                        '%Y-%m-%dT%H:%M:%SZ',
                        '%Y-%m-%d',
                        '%B %d, %Y',
                        '%b %d, %Y',
                        '%d/%m/%Y',
                        '%m/%d/%Y'
                    ]
                    
                    for fmt in date_formats:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            return parsed_date.strftime('%Y-%m-%d')
                        except ValueError:
                            continue
                except:
                    continue
        
        return None
    
    def extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from the blog post."""
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'advertisement']):
            element.decompose()
        
        # Try different content selectors
        content_selectors = [
            'article',
            '.post-content',
            '.entry-content',
            '.content',
            '.post-body',
            '.article-body',
            'main',
            '.main-content'
        ]
        
        for selector in content_selectors:
            content_element = soup.select_one(selector)
            if content_element:
                # Remove nested unwanted elements
                for unwanted in content_element(['nav', 'header', 'footer', 'aside', '.ads', '.advertisement']):
                    unwanted.decompose()
                
                text = content_element.get_text(separator='\n', strip=True)
                if len(text) > 200:  # Ensure we have substantial content
                    return text
        
        # Fallback to body content
        body_text = soup.get_text(separator='\n', strip=True)
        return body_text
    
    def detect_language(self, soup: BeautifulSoup) -> str:
        """Detect language from HTML tags."""
        lang = soup.get('lang')
        if lang:
            return lang.split('-')[0].lower()
        
        # Check meta tags
        meta_lang = soup.find('meta', attrs={'http-equiv': 'content-language'})
        if meta_lang:
            return meta_lang.get('content', '').split('-')[0].lower()
        
        return 'en'  # Default to English
    
    def scrape_blog(self, url: str) -> Dict:
        """Scrape a blog post and return structured data."""
        try:
            # Add delay to prevent blocking
            time.sleep(1)
            
            # Use proper headers
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9"
            }
            
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ''
            
            # Extract metadata
            author = self.extract_author(soup, url)
            publish_date = self.extract_publish_date(soup)
            language = self.detect_language(soup)
            content = self.extract_content(soup)
            
            # Get domain for region estimation
            domain = urlparse(url).netloc
            region = self._extract_region_from_domain(domain)
            
            return {
                'source_url': url,
                'source_type': 'blog',
                'author': author or 'Unknown',
                'published_date': publish_date or 'Unknown',
                'language': language,
                'region': region,
                'topic_tags': [],  # Will be populated by topic tagging module
                'trust_score': 0.0,  # Will be calculated by trust scoring module
                'content_chunks': [],  # Will be populated by chunking module
                'raw_content': content,
                'title': title_text
            }
            
        except requests.exceptions.RequestException as e:
            print(f"Network error scraping {url}: {str(e)}")
            return self._create_error_entry(url, 'blog', f"Network error: {str(e)}")
        except Exception as e:
            print(f"Error scraping {url}: {str(e)}")
            return self._create_error_entry(url, 'blog', str(e))
    
    def _create_error_entry(self, url: str, source_type: str, error_msg: str) -> Dict:
        """Create standardized error entry."""
        return {
            'source_url': url,
            'source_type': source_type,
            'error': error_msg,
            'author': 'Unknown',
            'published_date': 'Unknown',
            'language': 'en',
            'region': 'Unknown',
            'topic_tags': [],
            'trust_score': 0.0,
            'content_chunks': [],
            'raw_content': '',
            'title': 'Error: Failed to scrape'
        }
    
    def _extract_region_from_domain(self, domain: str) -> str:
        """Extract region from domain TLD."""
        tld = domain.split('.')[-1].upper()
        
        country_tlds = {
            'US': 'United States',
            'UK': 'United Kingdom',
            'CA': 'Canada',
            'AU': 'Australia',
            'DE': 'Germany',
            'FR': 'France',
            'JP': 'Japan',
            'IN': 'India',
            'BR': 'Brazil',
            'CN': 'China'
        }
        
        return country_tlds.get(tld, 'Unknown')


if __name__ == "__main__":
    scraper = BlogScraper()
    
    # Test URLs - replace with actual blog URLs
    test_urls = [
        "https://example.com/blog/post1",
        "https://example.com/blog/post2",
        "https://example.com/blog/post3"
    ]
    
    results = []
    for url in test_urls:
        result = scraper.scrape_blog(url)
        results.append(result)
        time.sleep(1)  # Be respectful to servers
    
    import json
    with open('../output/blogs.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"Scraped {len(results)} blog posts")
