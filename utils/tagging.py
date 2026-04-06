import re
from typing import List, Dict, Set
from collections import Counter
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
import string


class TopicTagger:
    def __init__(self):
        # Download required NLTK data
        # Note: NLTK data should be downloaded once using:
        # python -m nltk.downloader punkt stopwords
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            print("NLTK 'punkt' data not found. Run: python -m nltk.downloader punkt")
        
        try:
            nltk.data.find('corpora/stopwords')
        except LookupError:
            print("NLTK 'stopwords' data not found. Run: python -m nltk.downloader stopwords")
        
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        
        # Define topic categories with keywords
        self.topic_keywords = {
            'AI': [
                'artificial intelligence', 'machine learning', 'deep learning', 'neural network',
                'ai', 'ml', 'dl', 'algorithm', 'automation', 'robotics', 'computer vision',
                'natural language processing', 'nlp', 'chatgpt', 'gpt', 'llm', 'large language model'
            ],
            'Healthcare': [
                'health', 'medical', 'medicine', 'healthcare', 'hospital', 'doctor', 'patient',
                'treatment', 'therapy', 'disease', 'diagnosis', 'clinical', 'pharmaceutical',
                'drug', 'vaccine', 'surgery', 'nursing', 'public health', 'epidemiology'
            ],
            'Technology': [
                'technology', 'software', 'hardware', 'computer', 'programming', 'coding',
                'development', 'app', 'application', 'web', 'internet', 'digital', 'tech',
                'innovation', 'startup', 'silicon valley', 'programming language', 'database'
            ],
            'Science': [
                'science', 'research', 'study', 'experiment', 'scientific', 'discovery',
                'laboratory', 'physics', 'chemistry', 'biology', 'mathematics', 'statistics',
                'data', 'analysis', 'methodology', 'hypothesis', 'theory', 'evidence'
            ],
            'Business': [
                'business', 'finance', 'economics', 'market', 'investment', 'startup',
                'entrepreneur', 'company', 'corporate', 'revenue', 'profit', 'economy',
                'trade', 'commerce', 'industry', 'management', 'strategy', 'marketing'
            ],
            'Education': [
                'education', 'learning', 'school', 'university', 'college', 'student',
                'teacher', 'academic', 'curriculum', 'course', 'degree', 'research',
                'knowledge', 'training', 'skill', 'development', 'pedagogy'
            ],
            'Environment': [
                'environment', 'climate', 'sustainability', 'green', 'renewable', 'energy',
                'pollution', 'conservation', 'ecology', 'carbon', 'emissions', 'global warming',
                'recycling', 'waste', 'biodiversity', 'ecosystem'
            ],
            'Politics': [
                'politics', 'government', 'policy', 'election', 'democracy', 'congress',
                'president', 'senate', 'law', 'legislation', 'political', 'campaign',
                'vote', 'party', 'democrat', 'republican', 'parliament'
            ],
            'Sports': [
                'sports', 'football', 'basketball', 'baseball', 'soccer', 'tennis',
                'golf', 'swimming', 'athlete', 'team', 'game', 'match', 'championship',
                'olympics', 'fitness', 'exercise', 'training'
            ],
            'Entertainment': [
                'entertainment', 'movie', 'film', 'music', 'concert', 'theater', 'show',
                'celebrity', 'hollywood', 'television', 'tv', 'streaming', 'netflix',
                'gaming', 'video game', 'celebrity', 'actor', 'actress'
            ],
            'Food': [
                'food', 'cooking', 'recipe', 'restaurant', 'chef', 'cuisine', 'meal',
                'nutrition', 'diet', 'ingredient', 'baking', 'kitchen', 'delicious',
                'flavor', 'taste', 'organic', 'vegetarian', 'vegan'
            ],
            'Travel': [
                'travel', 'vacation', 'trip', 'tourism', 'hotel', 'flight', 'destination',
                'adventure', 'explore', 'journey', 'holiday', 'beach', 'mountain', 'city',
                'culture', 'attraction', 'guide', 'booking'
            ]
        }
        
        # Additional technical and medical terms
        self.technical_terms = {
            'Data Science': [
                'data science', 'analytics', 'big data', 'data mining', 'visualization',
                'statistics', 'predictive modeling', 'data analysis', 'data warehouse'
            ],
            'Cybersecurity': [
                'cybersecurity', 'security', 'hacking', 'malware', 'virus', 'firewall',
                'encryption', 'privacy', 'data breach', 'cyber attack', 'phishing'
            ],
            'Blockchain': [
                'blockchain', 'cryptocurrency', 'bitcoin', 'ethereum', 'nft', 'defi',
                'smart contract', 'digital currency', 'mining', 'wallet'
            ],
            'Mental Health': [
                'mental health', 'psychology', 'depression', 'anxiety', 'stress',
                'therapy', 'counseling', 'psychiatry', 'wellness', 'mindfulness'
            ]
        }
        
        # Merge all topic dictionaries
        self.all_topics = {**self.topic_keywords, **self.technical_terms}
    
    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text for topic extraction."""
        if not text:
            return []
        
        text = text.lower()
        
        # Remove punctuation and special characters
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Simple tokenization without NLTK
        tokens = text.split()
        
        # Remove stop words and short words
        stop_words = {'the', 'and', 'is', 'to', 'a', 'in', 'that', 'have', 'i', 'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at'}
        tokens = [token for token in tokens if token not in stop_words and len(token) > 2]
        
        return tokens
    
    def extract_topics_from_text(self, text: str, max_topics: int = 5) -> List[str]:
        """Extract topics from text using keyword matching."""
        if not text:
            return []
        
        text_lower = text.lower()
        topic_scores = {}
        
        # Score each topic based on keyword matches
        for topic, keywords in self.all_topics.items():
            score = 0
            matched_keywords = []
            
            for keyword in keywords:
                # Count occurrences of keyword
                count = text_lower.count(keyword.lower())
                if count > 0:
                    score += count
                    matched_keywords.append(keyword)
            
            if score > 0:
                # Bonus for multiple distinct keywords
                distinct_matches = len(set(matched_keywords))
                score += distinct_matches * 0.5
                topic_scores[topic] = score
        
        # Sort topics by score and return top N
        sorted_topics = sorted(topic_scores.items(), key=lambda x: x[1], reverse=True)
        return [topic for topic, score in sorted_topics[:max_topics]]
    
    def extract_topics_from_tokens(self, tokens: List[str], max_topics: int = 5) -> List[str]:
        """Extract topics from preprocessed tokens using frequency analysis."""
        if not tokens:
            return []
        
        # Count token frequencies
        token_freq = Counter(tokens)
        
        # Score topics based on token matches
        topic_scores = {}
        
        for topic, keywords in self.all_topics.items():
            score = 0
            matched_tokens = []
            
            for keyword in keywords:
                keyword_tokens = keyword.lower().split()
                
                # Check for multi-word keywords
                if len(keyword_tokens) > 1:
                    # Look for consecutive token matches
                    for i in range(len(tokens) - len(keyword_tokens) + 1):
                        window = ' '.join(tokens[i:i + len(keyword_tokens)])
                        if window == keyword.lower():
                            score += 2  # Higher weight for exact phrase matches
                            matched_tokens.extend(keyword_tokens)
                else:
                    # Single word keyword
                    if keyword.lower() in token_freq:
                        score += token_freq[keyword.lower()]
                        matched_tokens.append(keyword.lower())
            
            if score > 0:
                # Bonus for variety of matched tokens
                distinct_matches = len(set(matched_tokens))
                score += distinct_matches * 0.3
                topic_scores[topic] = score
        
        # Sort topics by score and return top N
        sorted_topics = sorted(topic_scores.items(), key=lambda x: x[1], reverse=True)
        return [topic for topic, score in sorted_topics[:max_topics]]
    
    def extract_topics_from_metadata(self, source_data: Dict) -> List[str]:
        """Extract topics from metadata fields."""
        topics = set()
        
        # Extract from title (higher weight)
        title = source_data.get('title', '')
        if title:
            title_topics = self.extract_topics_from_text(title, max_topics=3)
            topics.update(title_topics)
        
        # Extract from author/organization
        author = source_data.get('author', '')
        if author:
            author_lower = author.lower()
            # Check for institutional indicators
            if any(institution in author_lower for institution in ['university', 'institute', 'college', 'hospital']):
                topics.add('Education')
            if any(medical in author_lower for medical in ['dr', 'md', 'phd', 'medical']):
                topics.add('Healthcare')
        
        # Extract from source type
        source_type = source_data.get('source_type', '')
        if source_type == 'pubmed':
            topics.add('Healthcare')
            topics.add('Science')
        elif source_type == 'youtube':
            topics.add('Entertainment')
        
        # Extract from URL domain
        url = source_data.get('source_url', '')
        if url:
            domain = url.lower()
            if 'edu' in domain:
                topics.add('Education')
            elif 'gov' in domain:
                topics.add('Politics')
            elif any(medical in domain for medical in ['health', 'medical', 'nih', 'who']):
                topics.add('Healthcare')
        
        return list(topics)
    
    def generate_topic_tags(self, source_data: Dict, max_topics: int = 5) -> List[str]:
        """Generate comprehensive topic tags for a source."""
        all_topics = set()
        
        # Extract from raw content
        raw_content = source_data.get('raw_content', '')
        if raw_content:
            content_topics = self.extract_topics_from_text(raw_content, max_topics)
            all_topics.update(content_topics)
        
        # Extract from metadata
        metadata_topics = self.extract_topics_from_metadata(source_data)
        all_topics.update(metadata_topics)
        
        # Extract from tokens (additional coverage)
        tokens = self.preprocess_text(raw_content)
        if tokens:
            token_topics = self.extract_topics_from_tokens(tokens, max_topics)
            all_topics.update(token_topics)
        
        # Convert to list and limit
        topic_list = list(all_topics)
        
        # Sort by relevance (prioritize certain topics)
        priority_topics = ['AI', 'Healthcare', 'Science', 'Technology']
        prioritized = [t for t in priority_topics if t in topic_list]
        others = [t for t in topic_list if t not in priority_topics]
        
        final_topics = prioritized + others
        
        return final_topics[:max_topics]
    
    def get_topic_statistics(self, sources: List[Dict]) -> Dict:
        """Get statistics about topic distribution across sources."""
        all_topics = []
        source_types = {}
        
        for source in sources:
            topics = source.get('topic_tags', [])
            all_topics.extend(topics)
            
            source_type = source.get('source_type', 'unknown')
            if source_type not in source_types:
                source_types[source_type] = []
            source_types[source_type].extend(topics)
        
        # Overall topic frequency
        topic_freq = Counter(all_topics)
        
        # Topic frequency by source type
        topic_by_type = {}
        for source_type, topics in source_types.items():
            topic_by_type[source_type] = Counter(topics)
        
        return {
            'total_sources': len(sources),
            'overall_topic_frequency': dict(topic_freq.most_common(10)),
            'topic_frequency_by_source_type': {
                source_type: dict(freq.most_common(5))
                for source_type, freq in topic_by_type.items()
            },
            'most_common_topics': [topic for topic, count in topic_freq.most_common(5)]
        }


if __name__ == "__main__":
    # Test the topic tagger
    tagger = TopicTagger()
    
    # Test data
    test_sources = [
        {
            'source_url': 'https://pubmed.ncbi.nlm.nih.gov/12345678/',
            'source_type': 'pubmed',
            'author': 'Dr. John Smith, Harvard Medical School',
            'title': 'Machine Learning Applications in Medical Diagnosis',
            'raw_content': 'This study explores the use of artificial intelligence and machine learning algorithms for early detection of diseases. The research demonstrates how deep learning models can analyze medical images and patient data to improve diagnostic accuracy.',
            'topic_tags': []
        },
        {
            'source_url': 'https://www.youtube.com/watch?v=test123',
            'source_type': 'youtube',
            'author': 'Tech University',
            'title': 'Introduction to Data Science and Analytics',
            'raw_content': 'In this educational video, we cover the fundamentals of data science, including statistical analysis, data visualization, and machine learning techniques. Learn how to work with big data and build predictive models.',
            'topic_tags': []
        },
        {
            'source_url': 'https://example.com/blog/post',
            'source_type': 'blog',
            'author': 'Jane Doe',
            'title': 'Sustainable Living and Environmental Conservation',
            'raw_content': 'Discover practical tips for reducing your carbon footprint and living a more sustainable lifestyle. Learn about renewable energy, recycling, and environmental protection strategies.',
            'topic_tags': []
        }
    ]
    
    # Generate topic tags for each source
    for source in test_sources:
        topics = tagger.generate_topic_tags(source)
        source['topic_tags'] = topics
        print(f"Source: {source['title']}")
        print(f"Topics: {topics}")
        print("-" * 50)
    
    # Get overall statistics
    stats = tagger.get_topic_statistics(test_sources)
    print("Topic Statistics:")
    print(f"Most common topics: {stats['most_common_topics']}")
    print(f"Overall frequency: {stats['overall_topic_frequency']}")
