import requests
import time
from bs4 import BeautifulSoup
import json
import re
from typing import Dict, Optional


class PubMedScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.base_url = "https://pubmed.ncbi.nlm.nih.gov"
    
    def extract_pmid(self, url: str) -> Optional[str]:
        """Extract PubMed ID (PMID) from URL."""
        patterns = [
            r'pubmed\.ncbi\.nlm\.nih\.gov/(\d+)',
            r'pmid[:=]?(\d+)',
            r'PMID[:\s]*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def get_article_metadata(self, pmid: str) -> Dict:
        """Get article metadata using PubMed API and web scraping."""
        try:
            # Try PubMed E-utilities API first
            api_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
            params = {
                'db': 'pubmed',
                'id': pmid,
                'retmode': 'json',
                'rettype': 'abstract'
            }
            
            response = self.session.get(api_url, params=params, timeout=10)
            
            if response.status_code == 200:
                api_data = response.json()
                if 'result' in api_data and pmid in api_data['result']:
                    article_data = api_data['result'][pmid]
                    
                    # Get detailed abstract using efetch
                    abstract = self._get_abstract(pmid)
                    
                    return {
                        'title': article_data.get('title', ''),
                        'authors': self._parse_authors(article_data.get('authors', [])),
                        'journal': article_data.get('source', ''),
                        'pub_date': self._parse_pub_date(article_data.get('pubdate', '')),
                        'abstract': abstract,
                        'doi': article_data.get('doi', ''),
                        'volume': article_data.get('volume', ''),
                        'issue': article_data.get('issue', ''),
                        'pages': article_data.get('pages', ''),
                        'citation_count': self._get_citation_count(pmid)
                    }
            
            # Fallback to web scraping
            return self._scrape_article_page(pmid)
            
        except Exception as e:
            print(f"Error getting article metadata for PMID {pmid}: {str(e)}")
            return self._scrape_article_page(pmid)
    
    def _get_abstract(self, pmid: str) -> str:
        """Get article abstract using PubMed efetch."""
        try:
            efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
            params = {
                'db': 'pubmed',
                'id': pmid,
                'retmode': 'text',
                'rettype': 'abstract'
            }
            
            response = self.session.get(efetch_url, params=params, timeout=10)
            if response.status_code == 200:
                abstract_text = response.text.strip()
                # Remove "ABSTRACT" header if present
                abstract_text = re.sub(r'^ABSTRACT\s*:?\s*', '', abstract_text, flags=re.IGNORECASE)
                return abstract_text
        except Exception as e:
            print(f"Error getting abstract for PMID {pmid}: {str(e)}")
        
        return ''
    
    def _parse_authors(self, authors_list: List) -> str:
        """Parse authors list from API response."""
        if not authors_list:
            return ''
        
        author_names = []
        for author in authors_list:
            if isinstance(author, dict):
                name_parts = []
                if author.get('lastname'):
                    name_parts.append(author['lastname'])
                if author.get('forename'):
                    name_parts.append(author['forename'])
                elif author.get('initials'):
                    name_parts.append(author['initials'])
                
                if name_parts:
                    author_names.append(' '.join(name_parts))
            elif isinstance(author, str):
                author_names.append(author)
        
        return '; '.join(author_names[:10])  # Limit to first 10 authors
    
    def _parse_pub_date(self, pub_date_str: str) -> str:
        """Parse publication date from PubMed format."""
        if not pub_date_str:
            return ''
        
        # PubMed date formats: "2023 Jan", "2023 Jan-Feb", "2023", "2023 Winter"
        patterns = [
            r'(\d{4})\s+([A-Za-z]+)',  # 2023 Jan
            r'(\d{4})\s+([A-Za-z]+)\s*-\s*[A-Za-z]+',  # 2023 Jan-Feb
            r'(\d{4})\s+([A-Za-z]+\s+\d{1,2})',  # 2023 Jan 15
            r'(\d{4})',  # 2023
        ]
        
        for pattern in patterns:
            match = re.search(pattern, pub_date_str)
            if match:
                year = match.group(1)
                return year
        
        return pub_date_str
    
    def _get_citation_count(self, pmid: str) -> int:
        """Get citation count (approximate)."""
        try:
            # This is a simplified approach - in practice, you might use APIs like
            # Crossref, Google Scholar, or PubMed's citation network
            search_url = f"https://pubmed.ncbi.nlm.nih.gov/?term={pmid}[cited]"
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code == 200:
                # Look for citation count in the page
                content = response.text
                match = re.search(r'Cited by (\d+)', content)
                if match:
                    return int(match.group(1))
        except:
            pass
        
        return 0
    
    def _scrape_article_page(self, pmid: str) -> Dict:
        """Fallback method: scrape the PubMed article page."""
        try:
            url = f"{self.base_url}/{pmid}/"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title_elem = soup.find('h1', class_='heading-title')
            title = title_elem.get_text().strip() if title_elem else ''
            
            # Extract authors
            authors_elem = soup.find('div', class_='authors-list')
            authors = authors_elem.get_text().strip() if authors_elem else ''
            
            # Extract journal and publication info
            journal_elem = soup.find('div', class_='journal-title')
            journal = journal_elem.get_text().strip() if journal_elem else ''
            
            # Extract publication date
            pub_date_elem = soup.find('div', class_='publication-date')
            pub_date = pub_date_elem.get_text().strip() if pub_date_elem else ''
            
            # Extract abstract
            abstract_elem = soup.find('div', class_='abstract-content')
            abstract = abstract_elem.get_text().strip() if abstract_elem else ''
            
            # Extract DOI
            doi_elem = soup.find('a', href=re.compile(r'doi\.org'))
            doi = doi_elem.get_text().strip() if doi_elem else ''
            
            return {
                'title': title,
                'authors': authors,
                'journal': journal,
                'pub_date': pub_date,
                'abstract': abstract,
                'doi': doi,
                'volume': '',
                'issue': '',
                'pages': '',
                'citation_count': 0
            }
            
        except Exception as e:
            print(f"Error scraping article page for PMID {pmid}: {str(e)}")
            return {
                'title': '',
                'authors': '',
                'journal': '',
                'pub_date': '',
                'abstract': '',
                'doi': '',
                'volume': '',
                'issue': '',
                'pages': '',
                'citation_count': 0,
                'error': str(e)
            }
    
    def detect_language(self, article_data: Dict) -> str:
        """Detect language from article metadata."""
        title = article_data.get('title', '').lower()
        abstract = article_data.get('abstract', '').lower()
        content = f"{title} {abstract}"
        
        # Simple language detection based on common English words
        english_words = ['the', 'and', 'is', 'to', 'a', 'in', 'that', 'have', 'i', 'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at']
        word_count = len(content.split())
        
        if word_count > 0:
            english_word_count = sum(1 for word in english_words if word in content)
            if english_word_count / word_count > 0.05:
                return 'en'
        
        return 'en'  # Default to English
    
    def has_medical_disclaimer(self, article_data: Dict) -> bool:
        """Check if article contains medical disclaimer."""
        abstract = article_data.get('abstract', '').lower()
        title = article_data.get('title', '').lower()
        content = f"{title} {abstract}"
        
        disclaimer_keywords = [
            'disclaimer', 'not medical advice', 'consult doctor', 'medical professional',
            'healthcare provider', 'clinical trial', 'fda approved', 'peer reviewed'
        ]
        
        return any(keyword in content for keyword in disclaimer_keywords)
    
    def scrape_pubmed_article(self, url: str) -> Dict:
        """Scrape a PubMed article and return structured data."""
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
            
            # Extract PMID
            pmid = self.extract_pmid(url)
            
            # Get article metadata
            metadata = self.get_article_metadata(pmid)
            
            # Extract abstract
            abstract = self._get_abstract(pmid)
            
            # Parse authors and dates
            authors = self._parse_authors(metadata.get('authors', []))
            publish_date = self._parse_pub_date(metadata.get('pubdate', ''))
            
            # Get citation count
            citation_count = self._get_citation_count(pmid)
            
            # Detect language
            language = self.detect_language(metadata)
            
            # Check for medical disclaimer
            has_medical_disclaimer = self.has_medical_disclaimer(metadata)
            
            return {
                'source_url': url,
                'source_type': 'pubmed',
                'author': authors,
                'published_date': publish_date,
                'language': language,
                'region': 'United States',  # PubMed is US-based
                'topic_tags': [],  # Will be populated by topic tagging module
                'trust_score': 0.0,  # Will be calculated by trust scoring module
                'content_chunks': [],  # Will be populated by chunking module
                'raw_content': abstract,
                'title': metadata.get('title', ''),
                'journal': metadata.get('source', ''),
                'abstract': abstract,
                'doi': metadata.get('doi', ''),
                'citation_count': citation_count,
                'volume': metadata.get('volume', ''),
                'issue': metadata.get('issue', ''),
                'pages': metadata.get('pages', ''),
                'has_medical_disclaimer': has_medical_disclaimer
            }
            
        except requests.exceptions.RequestException as e:
            print(f"Network error scraping {url}: {str(e)}")
            return self._create_error_entry(url, 'pubmed', f"Network error: {str(e)}")
        except Exception as e:
            print(f"Error scraping {url}: {str(e)}")
            return self._create_error_entry(url, 'pubmed', str(e))
    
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
    
    def _extract_region_from_article(self, article_data: Dict) -> str:
        """Extract region from article metadata."""
        journal = article_data.get('journal', '').lower()
        authors = article_data.get('authors', '').lower()
        content = f"{journal} {authors}"
        
        # Look for country/region indicators in journal names or author affiliations
        region_keywords = {
            'usa': 'United States',
            'america': 'United States',
            'uk': 'United Kingdom',
            'britain': 'United Kingdom',
            'canada': 'Canada',
            'australia': 'Australia',
            'germany': 'Germany',
            'france': 'France',
            'japan': 'Japan',
            'india': 'India',
            'brazil': 'Brazil',
            'china': 'China'
        }
        
        for keyword, region in region_keywords.items():
            if keyword in content:
                return region
        
        return 'Unknown'


if __name__ == "__main__":
    scraper = PubMedScraper()
    
    # Test URLs - replace with actual PubMed URLs
    test_urls = [
        "https://pubmed.ncbi.nlm.nih.gov/12345678/"
    ]
    
    results = []
    for url in test_urls:
        result = scraper.scrape_pubmed_article(url)
        results.append(result)
        time.sleep(1)  # Be respectful to servers
    
    import json
    with open('../output/pubmed.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"Scraped {len(results)} PubMed articles")
