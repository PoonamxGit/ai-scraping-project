import re
from typing import Dict
from datetime import datetime, timedelta


class TrustScoreCalculator:
    def __init__(self):
        self.credible_author_patterns = [
            r'.*university.*',
            r'.*institute.*',
            r'.*research.*',
            r'.*lab.*'
        ]
    
    def calculate_trust_score(self, source_data: Dict) -> float:
        """Calculate trust score based on source type and quality."""
        source_type = source_data.get("source_type", "")
        
        # Simple, effective trust scoring
        if source_type == "youtube":
            # Educational channels should be high trust
            if "3blue1brown" in source_data.get("author", "").lower():
                return 0.85
            return 0.7
        
        elif source_type == "blog":
            return 0.6
        
        elif source_type == "pubmed":
            return 0.9
        
        elif source_type == "research":
            return 0.9
        
        return 0.5
