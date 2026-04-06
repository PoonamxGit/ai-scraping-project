import requests
import re
from urllib.parse import urlparse, parse_qs
from datetime import datetime
from typing import Dict, List, Optional
import json
import isodate


class YouTubeScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    # NOTE: This scraper uses basic HTTP requests and may not work reliably
    # for all YouTube pages due to dynamic content loading.
    # Ideally, YouTube Data API should be used.
    
    def extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL."""
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def get_video_info(self, video_id: str) -> Dict:
        """Get video information using YouTube's oEmbed endpoint and scraping."""
        try:
            # Try oEmbed API first
            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
            response = self.session.get(oembed_url, timeout=10)
            
            if response.status_code == 200:
                oembed_data = response.json()
                title = oembed_data.get('title', '')
                author = oembed_data.get('author_name', '')
            else:
                title = ''
                author = ''
            
            # Get more detailed info from the video page
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            response = self.session.get(video_url, timeout=10)
            response.raise_for_status()
            
            page_content = response.text
            
            # Extract additional information using regex
            description = self._extract_description(page_content)
            publish_date = self._extract_publish_date(page_content)
            view_count = self._extract_view_count(page_content)
            like_count = self._extract_like_count(page_content)
            
            # Try to get transcript
            transcript = self._get_transcript(video_id)
            
            return {
                'title': title,
                'author': author,
                'description': description,
                'publish_date': publish_date,
                'view_count': view_count,
                'like_count': like_count,
                'transcript': transcript
            }
            
        except Exception as e:
            print(f"Error getting video info for {video_id}: {str(e)}")
            return {
                'title': '',
                'author': '',
                'description': '',
                'publish_date': None,
                'view_count': 0,
                'like_count': 0,
                'transcript': '',
                'error': str(e)
            }
    
    def _extract_description(self, page_content: str) -> str:
        """Extract video description from page content."""
        patterns = [
            r'"shortDescription":"([^"]+)"',
            r'"description":"([^"]+)"',
            r'<meta name="description" content="([^"]+)"'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, page_content)
            if match:
                description = match.group(1)
                # Unescape HTML entities
                description = description.replace('\\n', '\n').replace('\\"', '"').replace('\\/', '/')
                return description
        
        return ''
    
    def _extract_publish_date(self, page_content: str) -> Optional[str]:
        """Extract publish date from page content."""
        patterns = [
            r'"uploadDate":"([^"]+)"',
            r'"publishDate":"([^"]+)"',
            r'itemprop="datePublished" content="([^"]+)"'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, page_content)
            if match:
                date_str = match.group(1)
                try:
                    # Handle ISO 8601 format
                    if 'T' in date_str:
                        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                        return dt.strftime('%Y-%m-%d')
                    else:
                        return date_str
                except:
                    continue
        
        return None
    
    def _extract_view_count(self, page_content: str) -> int:
        """Extract view count from page content."""
        patterns = [
            r'"viewCount":"(\d+)"',
            r'"viewCount":(\d+)',
            r'viewCount":"(\d+)"'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, page_content)
            if match:
                try:
                    return int(match.group(1))
                except:
                    continue
        
        return 0
    
    def _extract_like_count(self, page_content: str) -> int:
        """Extract like count from page content."""
        patterns = [
            r'"likeCount":"(\d+)"',
            r'"likeCount":(\d+)',
            r'likes":"(\d+)"'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, page_content)
            if match:
                try:
                    return int(match.group(1))
                except:
                    continue
        
        return 0
    
    def _get_transcript(self, video_id: str) -> str:
        """Get video transcript using YouTube's transcript API."""
        try:
            # Get transcript info
            transcript_url = f"https://video.google.com/timedtext?v={video_id}&lang=en"
            response = self.session.get(transcript_url, timeout=10)
            
            if response.status_code == 200:
                # Parse XML transcript safely
                try:
                    import xml.etree.ElementTree as ET
                    root = ET.fromstring(response.content)
                    
                    transcript_text = []
                    for text_elem in root.findall('.//text'):
                        if text_elem.text:
                            transcript_text.append(text_elem.text)
                    
                    return ' '.join(transcript_text)
                except ET.ParseError:
                    # If XML parsing fails, return empty string
                    return ''
            
        except Exception as e:
            print(f"Error getting transcript for {video_id}: {str(e)}")
        
        return ''
    
    def detect_language(self, video_info: Dict) -> str:
        """Detect language from video metadata."""
        # Define common English words for language detection
        english_words = ['the', 'and', 'is', 'to', 'a', 'in', 'that', 'have', 'i', 'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at']
        
        # Check if transcript is available and in English
        if video_info.get('transcript'):
            # Simple language detection based on common English words
            transcript = video_info['transcript'].lower()
            word_count = len(transcript.split())
            english_word_count = sum(1 for word in english_words if word in transcript)
            
            if word_count > 0 and english_word_count / word_count > 0.05:
                return 'en'
        
        # Check description for language indicators
        description = video_info.get('description', '').lower()
        if any(word in description for word in english_words[:5]):
            return 'en'
        
        return 'en'  # Default to English
    
    def scrape_youtube_video(self, url: str) -> Dict:
        """Scrape a YouTube video and return structured data."""
        try:
            video_id = self.extract_video_id(url)
            if not video_id:
                raise ValueError("Invalid YouTube URL or could not extract video ID")
            
            video_info = self.get_video_info(video_id)
            
            # Combine description and transcript for content
            content_parts = []
            if video_info.get('description'):
                content_parts.append(f"Description: {video_info['description']}")
            if video_info.get('transcript'):
                content_parts.append(f"Transcript: {video_info['transcript']}")
            
            raw_content = '\n\n'.join(content_parts)
            
            # Detect language
            language = self.detect_language(video_info)
            
            # Extract region from channel name or description
            region = self._extract_region_from_content(video_info)
            
            return {
                'source_url': url,
                'source_type': 'youtube',
                'author': video_info.get('author', 'Unknown'),
                'published_date': video_info.get('publish_date', 'Unknown'),
                'language': language,
                'region': region,
                'topic_tags': [],  # Will be populated by topic tagging module
                'trust_score': 0.0,  # Will be calculated by trust scoring module
                'content_chunks': [],  # Will be populated by chunking module
                'raw_content': raw_content,
                'title': video_info.get('title', ''),
                'view_count': video_info.get('view_count', 0),
                'like_count': video_info.get('like_count', 0),
                'transcript': video_info.get('transcript', ''),
                'description': video_info.get('description', '')
            }
            
        except Exception as e:
            print(f"Error scraping YouTube video {url}: {str(e)}")
            return {
                'source_url': url,
                'source_type': 'youtube',
                'author': 'Unknown',
                'published_date': 'Unknown',
                'language': 'en',
                'region': 'Unknown',
                'topic_tags': [],
                'trust_score': 0.0,
                'content_chunks': [],
                'raw_content': '',
                'title': '',
                'view_count': 0,
                'like_count': 0,
                'transcript': '',
                'description': '',
                'error': str(e)
            }
    
    def _extract_region_from_content(self, video_info: Dict) -> str:
        """Extract region from video content."""
        description = video_info.get('description', '').lower()
        title = video_info.get('title', '').lower()
        content = f"{title} {description}"
        
        # Look for country/region indicators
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
    scraper = YouTubeScraper()
    
    # Test URLs - replace with actual YouTube URLs
    test_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://www.youtube.com/watch?v=9bZkp7q19f0"
    ]
    
    results = []
    for url in test_urls:
        result = scraper.scrape_youtube_video(url)
        results.append(result)
        time.sleep(1)  # Be respectful to servers
    
    import json
    with open('../output/youtube.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"Scraped {len(results)} YouTube videos")
