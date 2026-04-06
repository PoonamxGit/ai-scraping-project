import re
from datetime import datetime
from typing import Dict, List
from urllib.parse import urlparse


class TrustScoreCalculator:
    def __init__(self):
        # Known credible domains and their base authority scores
        self.domain_authority_scores = {
            # Academic and research institutions
            'edu': 0.9,
            'ac.uk': 0.9,
            'ac.in': 0.85,
            'ac.jp': 0.85,
            'ac.de': 0.85,
            'ac.fr': 0.85,
            
            # Government domains
            'gov': 0.95,
            'gov.uk': 0.95,
            'gov.in': 0.9,
            'gov.au': 0.9,
            'gov.ca': 0.9,
            
            # Medical and scientific organizations
            'nih.gov': 0.95,
            'who.int': 0.95,
            'cdc.gov': 0.95,
            'fda.gov': 0.95,
            'mayo.edu': 0.9,
            'hopkinsmedicine.org': 0.9,
            'pubmed.ncbi.nlm.nih.gov': 0.95,
            'nature.com': 0.9,
            'science.org': 0.9,
            'cell.com': 0.9,
            'nejm.org': 0.95,
            'thelancet.com': 0.95,
            'jama.com': 0.9,
            'bmj.com': 0.9,
            
            # Reputable news sources
            'reuters.com': 0.8,
            'ap.org': 0.8,
            'bbc.com': 0.8,
            'npr.org': 0.75,
            'pbs.org': 0.75,
            'nytimes.com': 0.7,
            'washingtonpost.com': 0.7,
            'wsj.com': 0.7,
            
            # Tech companies and blogs
            'medium.com': 0.6,
            'github.io': 0.65,
            'stackoverflow.com': 0.75,
            'wikipedia.org': 0.7,
            
            # YouTube
            'youtube.com': 0.5,
            'youtu.be': 0.5
        }
        
        # Known credible author patterns
        self.credible_author_patterns = [
            r'^[A-Z][a-z]+\s+[A-Z][a-z]+$',  # Proper name format
            r'^[A-Z]\.\s*[A-Z][a-z]+$',       # Initial + last name
            r'^[A-Z][a-z]+\s+[A-Z]\.\s*[A-Z]\.$'  # First name + initials
        ]
        
        # Spam and low-credibility indicators
        self.spam_indicators = [
            'click here',
            'buy now',
            'limited time',
            'act now',
            'guaranteed',
            'free money',
            'make money fast',
            'lose weight fast',
            'miracle cure',
            'secret revealed',
            'shocking truth',
            'doctors hate'
        ]
        
        # Medical disclaimer keywords
        self.medical_disclaimer_keywords = [
            'not medical advice',
            'consult doctor',
            'medical professional',
            'healthcare provider',
            'clinical trial',
            'fda approved',
            'peer reviewed',
            'evidence-based',
            'clinical guidelines',
            'medical disclaimer'
        ]
    
    def calculate_trust_score(self, source_data: Dict) -> float:
        """
        Calculate trust score based on multiple factors.
        
        Trust Score = f(
            author_credibility,
            citation_count,
            domain_authority,
            recency,
            medical_disclaimer_presence
        )
        
        Returns: float between 0.0 and 1.0
        """
        
        # Extract individual factor scores
        author_score = self._calculate_author_credibility(source_data)
        citation_score = self._calculate_citation_score(source_data)
        domain_score = self._calculate_domain_authority(source_data)
        recency_score = self._calculate_recency_score(source_data)
        disclaimer_score = self._calculate_medical_disclaimer_score(source_data)
        
        # Apply abuse prevention penalties
        spam_penalty = self._calculate_spam_penalty(source_data)
        
        # Calculate weighted average
        weights = {
            'author': 0.25,
            'citation': 0.20,
            'domain': 0.25,
            'recency': 0.15,
            'disclaimer': 0.10,
            'spam': 0.05  # Penalty weight
        }
        
        base_score = (
            author_score * weights['author'] +
            citation_score * weights['citation'] +
            domain_score * weights['domain'] +
            recency_score * weights['recency'] +
            disclaimer_score * weights['disclaimer']
        )
        
        # Apply spam penalty
        final_score = max(0.0, base_score - spam_penalty * weights['spam'])
        
        # Ensure score is within bounds
        return min(1.0, max(0.0, final_score))
    
    def _calculate_author_credibility(self, source_data: Dict) -> float:
        """Calculate author credibility score."""
        author = source_data.get('author', '').strip()
        source_type = source_data.get('source_type', '')
        
        if not author or author == 'Unknown':
            return 0.1
        
        # Different scoring based on source type
        if source_type == 'pubmed':
            # Academic authors get higher base score
            if ';' in author:  # Multiple authors
                return 0.8
            elif any(pattern.match(author) for pattern in [re.compile(p) for p in self.credible_author_patterns]):
                return 0.9
            else:
                return 0.6
        
        elif source_type == 'youtube':
            # YouTube channels vary widely
            if any(keyword in author.lower() for keyword in ['university', 'college', 'institute', 'research']):
                return 0.7
            elif len(author) > 2 and author[0].isupper():
                return 0.5
            else:
                return 0.3
        
        else:  # blog
            # Check for credible author patterns
            if any(pattern.match(author) for pattern in [re.compile(p) for p in self.credible_author_patterns]):
                return 0.7
            elif any(keyword in author.lower() for keyword in ['dr', 'prof', 'md', 'phd']):
                return 0.6
            else:
                return 0.4
    
    def _calculate_recency_score(self, source_data: Dict) -> float:
        """Calculate recency score based on publication date."""
        pub_date = source_data.get('published_date', '')
        source_type = source_data.get('source_type', '')
        
        if not pub_date or pub_date == 'Unknown':
            return 0.3
        
        try:
            # Parse different date formats
            if len(pub_date) == 4:  # Year only
                pub_year = int(pub_date)
                pub_date_obj = datetime(pub_year, 1, 1)
            else:
                # Try to parse full date
                pub_date_obj = datetime.strptime(pub_date, '%Y-%m-%d')
            
            current_year = datetime.now().year
            years_old = current_year - pub_date_obj.year
            
            # Different recency requirements for different source types
            if source_type == 'pubmed':
                # Medical content has longer shelf life
                if years_old <= 1:
                    return 1.0
                elif years_old <= 3:
                    return 0.9
                elif years_old <= 5:
                    return 0.8
                elif years_old <= 10:
                    return 0.6
                elif years_old <= 20:
                    return 0.4
                else:
                    return 0.2
            
            else:
                # News and general content
                if years_old <= 0:
                    return 1.0
                elif years_old <= 1:
                    return 0.8
                elif years_old <= 2:
                    return 0.6
                elif years_old <= 5:
                    return 0.4
                else:
                    return 0.2
        
        except:
            return 0.3
    
    def _calculate_medical_disclaimer_score(self, source_data: Dict) -> float:
        """Calculate medical disclaimer presence score."""
        content = source_data.get('raw_content', '').lower()
        title = source_data.get('title', '').lower()
        description = source_data.get('description', '').lower()
        source_type = source_data.get('source_type', '')
        
        combined_text = f"{title} {content} {description}"
        
        # Check for medical disclaimer keywords
        disclaimer_found = any(keyword in combined_text for keyword in self.medical_disclaimer_keywords)
        
        # Check if content is medical in nature
        medical_keywords = ['health', 'medical', 'disease', 'treatment', 'medicine', 'doctor', 'patient', 'clinical', 'therapy', 'diagnosis']
        is_medical = any(keyword in combined_text for keyword in medical_keywords)
        
        if not is_medical:
            # Non-medical content gets neutral score
            return 0.5
        
        if disclaimer_found:
            return 1.0
        else:
            # Medical content without disclaimer gets penalty
            return 0.2
    
    def _calculate_spam_penalty(self, source_data: Dict) -> float:
        """Calculate spam penalty score."""
        content = source_data.get('raw_content', '').lower()
        title = source_data.get('title', '').lower()
        description = source_data.get('description', '').lower()
        
        combined_text = f"{title} {content} {description}"
        
        # Count spam indicators
        spam_count = sum(1 for indicator in self.spam_indicators if indicator in combined_text)
        
        # Check for excessive capitalization
        excessive_caps = sum(1 for char in title if char.isupper()) / len(title) if title else 0
        
        # Check for excessive punctuation
        excessive_punct = combined_text.count('!') + combined_text.count('?')
        
        # Calculate penalty
        penalty = 0.0
        
        if spam_count >= 3:
            penalty += 0.5
        elif spam_count >= 1:
            penalty += 0.2
        
        if excessive_caps > 0.5:
            penalty += 0.3
        
        if excessive_punct > 5:
            penalty += 0.2
        
        return min(1.0, penalty)
    
    def get_score_breakdown(self, source_data: Dict) -> Dict:
        """Get detailed breakdown of trust score components."""
        return {
            'author_credibility': self._calculate_author_credibility(source_data),
            'citation_score': self._calculate_citation_score(source_data),
            'domain_authority': self._calculate_domain_authority(source_data),
            'recency_score': self._calculate_recency_score(source_data),
            'medical_disclaimer': self._calculate_medical_disclaimer_score(source_data),
            'spam_penalty': self._calculate_spam_penalty(source_data),
            'final_score': self.calculate_trust_score(source_data)
        }


if __name__ == "__main__":
    # Test the trust score calculator
    calculator = TrustScoreCalculator()
    
    # Test data
    test_sources = [
        {
            'source_url': 'https://pubmed.ncbi.nlm.nih.gov/12345678/',
            'source_type': 'pubmed',
            'author': 'Smith J; Johnson A; Brown B',
            'published_date': '2022',
            'raw_content': 'This is a medical study about treatment...',
            'title': 'Clinical Trial Results',
            'citation_count': 150,
            'has_medical_disclaimer': True
        },
        {
            'source_url': 'https://www.youtube.com/watch?v=test123',
            'source_type': 'youtube',
            'author': 'Dr. John Smith',
            'published_date': '2023-01-15',
            'raw_content': 'Medical education video...',
            'title': 'Health Tips',
            'view_count': 50000,
            'like_count': 1000
        },
        {
            'source_url': 'https://example.com/blog/post',
            'source_type': 'blog',
            'author': 'John Doe',
            'published_date': '2021-05-10',
            'raw_content': 'Click here to buy now! Limited time offer!',
            'title': 'AMAZING DEAL!!! BUY NOW!!!'
        }
    ]
    
    for source in test_sources:
        score = calculator.calculate_trust_score(source)
        breakdown = calculator.get_score_breakdown(source)
        
        print(f"Source: {source['source_type']}")
        print(f"Trust Score: {score:.3f}")
        print(f"Breakdown: {breakdown}")
        print("-" * 50)
