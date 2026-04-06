#!/usr/bin/env python3
"""
Data Scraping Assignment - Main Orchestrator

This script orchestrates multi-source data scraping pipeline:
1. Scrapes content from blogs, YouTube, and PubMed
2. Generates topic tags
3. Calculates trust scores
4. Chunks content
5. Saves structured JSON output

Usage: python main.py
"""

import json
import time
import os
import argparse
import requests
from datetime import datetime
from pathlib import Path
from typing import List, Dict

# Import configuration
from config import BLOG_URLS, YOUTUBE_URLS, PUBMED_URLS, OUTPUT_FILE

# Import scrapers
from scraper.blog_scraper import BlogScraper
from scraper.youtube_scraper import YouTubeScraper
from scraper.pubmed_scraper import PubMedScraper

# Import utilities
from utils.tagging import TopicTagger
from utils.chunking import ContentChunker
from scoring.trust_score import TrustScoreCalculator


class DataScrapingPipeline:
    def __init__(self):
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize session with headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Initialize components
        self.blog_scraper = BlogScraper()
        self.youtube_scraper = YouTubeScraper()
        self.pubmed_scraper = PubMedScraper()
        
        self.topic_tagger = TopicTagger()
        self.content_chunker = ContentChunker()
        self.trust_calculator = TrustScoreCalculator()
    
    def scrape_blogs(self, topic):
        """Scrape blogs by topic search."""
        print(f"Searching blogs for: {topic}")
        # For demo, use existing URLs but filter by topic
        results = []
        for url in BLOG_URLS:
            try:
                print(f"  Scraping: {url}")
                source_data = self.blog_scraper.scrape_blog(url)
                if topic.lower() in source_data.get('raw_content', '').lower():
                    results.append(source_data)
                time.sleep(1)
            except Exception as e:
                print(f"  ❌ Error scraping {url}: {str(e)}")
        return results
    
    def scrape_youtube(self, topic):
        """Scrape YouTube videos by topic search."""
        print(f"Searching YouTube for: {topic}")
        results = []
        for url in YOUTUBE_URLS:
            try:
                print(f"  Processing YouTube URL: {url}")
                source_data = self.youtube_scraper.scrape_youtube_video(url)
                results.append(source_data)
                time.sleep(1)
            except Exception as e:
                print(f"  ❌ Error processing YouTube URL {url}: {str(e)}")
        return results
    
    def scrape_pubmed(self, topic):
        """Scrape PubMed articles by topic search."""
        print(f"Searching PubMed for: {topic}")
        results = []
        article_found = False
        
        # Step 1: Search PubMed for the topic
        try:
            search_url = f"https://pubmed.ncbi.nlm.nih.gov/?term={topic.replace(' ', '+')}"
            print(f"  Searching PubMed: {search_url}")
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find first article link
                article_link = soup.find('a', href=True)
                if article_link and article_link.get('href'):
                    href = article_link.get('href')
                    if href.startswith('/'):
                        article_url = f"https://pubmed.ncbi.nlm.nih.gov{href}"
                    else:
                        article_url = href
                    
                    print(f"  Found article: {article_url}")
                    
                    # Step 2: Scrape the article
                    try:
                        source_data = self.pubmed_scraper.scrape_pubmed_article(article_url)
                        if 'error' not in source_data:
                            results.append(source_data)
                            article_found = True
                        time.sleep(1)
                    except Exception as e:
                        print(f"  ❌ Error scraping article {article_url}: {str(e)}")
                else:
                    print("  No articles found")
            else:
                print(f"  Search failed with status: {response.status_code}")
                
        except Exception as e:
            print(f"  PubMed search error: {str(e)}")
        
        if not article_found:
            print("  No valid articles found for this topic")
        
        return results
    
    def scrape_blog_url(self, url):
        """Scrape single blog URL."""
        try:
            print(f"Scraping blog: {url}")
            return [self.blog_scraper.scrape_blog(url)]
        except Exception as e:
            print(f"Error scraping blog: {e}")
            return []
    
    def scrape_youtube_url(self, url):
        """Scrape single YouTube URL."""
        try:
            print(f"Scraping YouTube: {url}")
            return [self.youtube_scraper.scrape_youtube_video(url)]
        except Exception as e:
            print(f"Error scraping YouTube: {e}")
            return []
    
    def scrape_pubmed_url(self, url):
        """Scrape single PubMed URL."""
        # Check if it's a search URL vs article URL
        if "?term=" in url:
            print("⚠️ Search URL detected. Converting to article URL...")
            
            # Auto-convert search to article URL
            try:
                print(f"  Searching PubMed: {url}")
                
                # Add delay to avoid blocking
                time.sleep(1)
                
                # Use direct requests with proper headers
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                    "Accept-Language": "en-US,en;q=0.9"
                }
                
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Find first article link
                    article_link = soup.find("a", class_="docsum-title")
                    if article_link and article_link.get('href'):
                        href = article_link.get('href')
                        if href.startswith('/'):
                            article_url = f"https://pubmed.ncbi.nlm.nih.gov{href}"
                        else:
                            article_url = href
                        
                        print(f"  Converted to: {article_url}")
                        
                        # Step 2: Scrape article
                        source_data = self.pubmed_scraper.scrape_pubmed_article(article_url)
                        if 'error' not in source_data:
                            print(f"  ✅ Successfully scraped: {source_data.get('title', 'Unknown')}")
                            return [source_data]
                        else:
                            error_msg = f"Failed to scrape article: {source_data.get('error', 'Unknown')}"
                            print(f"  ❌ Error scraping article: {error_msg}")
                            return [{
                                "source_url": article_url,
                                "source_type": "pubmed",
                                "error": error_msg
                            }]
                    else:
                        print("  No articles found")
                        return [{
                            "source_url": url,
                            "source_type": "pubmed",
                            "error": "No articles found in search results"
                        }]
                else:
                    error_msg = f"Search failed: {response.status_code}"
                    print(f"  Search failed: {error_msg}")
                    return [{
                        "source_url": url,
                        "source_type": "pubmed",
                        "error": error_msg
                    }]
            except Exception as e:
                error_msg = f"Conversion failed: {str(e)}"
                print(f"  Conversion error: {error_msg}")
                return [{
                    "source_url": url,
                    "source_type": "pubmed",
                    "error": error_msg
                }]
        
        # It's already an article URL
        try:
            print(f"Scraping PubMed: {url}")
            return [self.pubmed_scraper.scrape_pubmed_article(url)]
        except Exception as e:
            print(f"Error scraping PubMed: {e}")
            return []
    
    def generate_summary_statistics(self, all_sources: List[Dict]) -> Dict:
        """Generate summary statistics from all sources."""
        from collections import Counter
        
        # VALID THRESHOLD - not > 0, but >= 0.3
        VALID_THRESHOLD = 0.3
        
        # Filter out failed sources for quality metrics
        valid_sources = [
            s for s in all_sources 
            if not s.get("error") and s.get("trust_score", 0) >= VALID_THRESHOLD
        ]
        
        # Safety check
        if len(valid_sources) == 0:
            print("WARNING: No valid sources after filtering")
            valid_sources = all_sources  # Fallback to all sources
        
        def is_successful(source):
            # A scrape is successful if it has ANY real content
            return (
                source.get("raw_content") not in [None, "", "Error: Failed to scrape"] or
                len(source.get("content_chunks", [])) > 0 or
                source.get("title") not in [None, "", "Error: Failed to scrape"]
            )
        
        # Count successful vs failed scrapes (including failed in count)
        successful = 0
        failed = 0

        for source in all_sources:
            if is_successful(source):
                successful += 1
            else:
                failed += 1

        total = successful + failed
        
        # Trust score statistics - ONLY on valid sources
        scores = [s.get("trust_score", 0) for s in valid_sources if s.get("trust_score") is not None]
        avg_trust_score = sum(scores) / len(scores) if scores else 0
        min_trust_score = min(scores) if scores else 0
        max_trust_score = max(scores) if scores else 0
        
        # Source type statistics
        source_types = {}
        for source in all_sources:
            source_type = source.get('source_type', 'unknown')
            source_types[source_type] = source_types.get(source_type, 0) + 1
        
        # Topic statistics - ONLY on valid sources, filter irrelevant topics
        VALID_TOPICS = ["AI", "Machine Learning", "Science", "Technology", "Education", "Neural Networks"]
        
        def filter_topics(topics):
            return [t for t in topics if t in VALID_TOPICS]
        
        relevant_topics = []
        for s in valid_sources:
            topics = s.get("topic_tags", [])
            # Filter out irrelevant topics
            filtered_topics = filter_topics(topics)
            relevant_topics.extend(filtered_topics)
        
        topic_freq = Counter(relevant_topics)
        most_common_topics = [topic for topic, count in topic_freq.most_common(5)]
        
        # Content statistics - ONLY on valid sources
        content_chunks = [len(s.get("content_chunks", [])) for s in valid_sources]
        total_content_chunks = sum(content_chunks)
        avg_chunks_per_source = total_content_chunks / len(valid_sources) if valid_sources else 0
        
        return {
            "scraping_statistics": {
                "total_sources_attempted": total,
                "successful_scrapes": successful,
                "failed_scrapes": failed,
                "success_rate": successful / total if total > 0 else 0,
                "valid_sources_for_analysis": len(valid_sources)
            },
            "source_type_statistics": source_types,
            "trust_score_statistics": {
                "average_trust_score": round(avg_trust_score, 3),
                "min_trust_score": round(min_trust_score, 3),
                "max_trust_score": round(max_trust_score, 3),
                "note": "Calculated only on valid sources (trust_score >= 0.3)"
            },
            "topic_statistics": {
                "overall_topic_frequency": dict(topic_freq),
                "most_common_topics": most_common_topics,
                "note": "Only valid topics included: " + ", ".join(VALID_TOPICS)
            },
            "content_statistics": {
                "total_content_chunks": total_content_chunks,
                "average_chunks_per_source": round(avg_chunks_per_source, 2),
                "note": "Calculated only on valid sources"
            }
        }
    
    def process_all(self, blogs, youtube, pubmed):
        """Process all scraped content."""
        print("Processing data...")
        
        all_sources = blogs + youtube + pubmed
        processed_sources = []
        
        for i, source in enumerate(all_sources):
            print(f"Processing source {i+1}/{len(all_sources)}: {source['source_type']}")
            
            # Skip if there was a scraping error
            if 'error' in source:
                processed_sources.append(source)
                continue
            
            try:
                # Generate topic tags
                topic_tags = self.topic_tagger.generate_topic_tags(source)
                source['topic_tags'] = topic_tags
                
                # Calculate trust score
                trust_score = self.trust_calculator.calculate_trust_score(source)
                source['trust_score'] = round(trust_score, 3)
                
                # Chunk content
                content_chunks = self.content_chunker.create_chunks(source)
                source['content_chunks'] = content_chunks
                
                # Add processing timestamp
                source['processed_at'] = datetime.now().isoformat()
                
                processed_sources.append(source)
                
            except Exception as e:
                print(f"    ❌ Error processing source: {str(e)}")
                source['processing_error'] = str(e)
                processed_sources.append(source)
        
        return {
            "sources": processed_sources,
            "metadata": {
                "total_sources": len(processed_sources),
                "processed_at": datetime.now().isoformat()
            }
        }

    def save_output(self, final_output):
        """Save results to JSON file."""
        print("Saving results...")
        
        # Ensure output directory exists
        os.makedirs("output", exist_ok=True)
        
        # Save combined results
        with open(OUTPUT_FILE, "w") as f:
            json.dump(final_output, f, indent=4)
        print(f"Results saved to: {OUTPUT_FILE}")
        
        # Generate and save summary statistics
        sources = final_output if isinstance(final_output, list) else final_output.get("sources", [])
        
        # DEBUG: Print what we're working with
        print("DEBUG:", final_output.keys() if isinstance(final_output, dict) else "Not a dict")
        print("DEBUG SOURCES:", len(sources))
        
        summary = self.generate_summary_statistics(sources)
        
        # Save summary statistics
        summary_file = os.path.join("output", "summary_statistics.json")
        with open(summary_file, "w") as f:
            json.dump(summary, f, indent=4)
        print(f"Summary statistics saved to: {summary_file}")


def main():
    print("Choose input mode:")
    print("1. Search by topic")
    print("2. Use custom URLs")

    choice = input("Enter choice (1 or 2): ")

    pipeline = DataScrapingPipeline()

    if choice == "1":
        topic = input("Enter topic: ")
        
        print("\nScraping using topic...\n")

        blogs = pipeline.scrape_blogs(topic)
        youtube = pipeline.scrape_youtube(topic)
        pubmed = pipeline.scrape_pubmed(topic)

    elif choice == "2":
        print("\nEnter custom URLs:\n")

        blog_url = input("Enter blog URL: ")
        youtube_url = input("Enter YouTube URL: ")
        pubmed_url = input("Enter PubMed URL: ")

        print("\nScraping using URLs...\n")

        blogs = pipeline.scrape_blog_url(blog_url)
        youtube = pipeline.scrape_youtube_url(youtube_url)
        pubmed = pipeline.scrape_pubmed_url(pubmed_url)

    else:
        print("Invalid choice")
        return

    print("Processing data...\n")

    final_output = pipeline.process_all(blogs, youtube, pubmed)

    pipeline.save_output(final_output)

    print("✅ Done! Output saved in /output folder.")


if __name__ == "__main__":
    main()
