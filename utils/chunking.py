import re
from typing import List, Dict, Tuple
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords


class ContentChunker:
    def __init__(self, max_chunk_length: int = 500, overlap: int = 50):
        """
        Initialize the content chunker.
        
        Args:
            max_chunk_length: Maximum length of each chunk in characters
            overlap: Number of characters to overlap between chunks
        """
        self.max_chunk_length = max_chunk_length
        self.overlap = overlap
        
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
    
    def chunk_by_paragraph(self, content: str) -> List[str]:
        """Chunk content by paragraphs."""
        if not content:
            return []
        
        # Split by double newlines (paragraphs)
        paragraphs = re.split(r'\n\s*\n', content.strip())
        
        # Filter out empty paragraphs and clean whitespace
        paragraphs = [para.strip() for para in paragraphs if para.strip()]
        
        # Further split very long paragraphs
        chunks = []
        for paragraph in paragraphs:
            if len(paragraph) <= self.max_chunk_length:
                chunks.append(paragraph)
            else:
                # Split long paragraphs by sentences
                sentence_chunks = self.chunk_by_sentences(paragraph)
                chunks.extend(sentence_chunks)
        
        return chunks
    
    def chunk_by_sentences(self, content: str) -> List[str]:
        """Chunk content by sentences with semantic grouping."""
        if not content:
            return []
        
        # Use basic sentence splitting as fallback
        sentences = []
        # Split by common sentence delimiters
        import re
        sentence_list = re.split(r'[.!?]+', content)
        
        # Clean and filter sentences
        for sentence in sentence_list:
            sentence = sentence.strip()
            if len(sentence) > 10:  # Only keep meaningful sentences
                sentences.append(sentence)
        
        if not sentences:
            return [content[:self.max_chunk_length]] if content else []
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            # Check if adding this sentence would exceed max length
            if len(current_chunk) + len(sentence) + 1 <= self.max_chunk_length:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
            else:
                # Save current chunk and start new one
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        # Add the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def chunk_by_fixed_length(self, content: str) -> List[str]:
        """Chunk content by fixed character length with overlap."""
        if not content:
            return []
        
        content = content.strip()
        chunks = []
        
        start = 0
        while start < len(content):
            # Calculate end position
            end = start + self.max_chunk_length
            
            # If this is the last chunk, take whatever remains
            if end >= len(content):
                chunks.append(content[start:])
                break
            
            # Try to break at word boundary
            chunk = content[start:end]
            
            # Find the last space to avoid cutting words
            last_space = chunk.rfind(' ')
            if last_space > self.max_chunk_length * 0.8:  # Don't go back too far
                chunk = chunk[:last_space]
                end = start + last_space
            
            chunks.append(chunk.strip())
            
            # Calculate next start with overlap
            start = end - self.overlap
            if start < 0:
                start = 0
        
        return chunks
    
    def chunk_by_semantic_units(self, content: str) -> List[str]:
        """Chunk content by semantic units (sections, subsections, etc.)."""
        if not content:
            return []
        
        # Look for common section markers
        section_patterns = [
            r'\n(?=\d+\.\s)',           # Numbered sections (1., 2., etc.)
            r'\n(?=[A-Z][a-z]+\s*:)',   # Headers with colons
            r'\n(?=#{1,6}\s)',          # Markdown headers
            r'\n(?=[A-Z][A-Z\s]+:)',    # ALL CAPS headers
            r'\n(?=\*\s)',              # Bullet points
            r'\n(?=-\s)',              # Dash list items
        ]
        
        chunks = [content]
        
        # Apply each pattern progressively
        for pattern in section_patterns:
            new_chunks = []
            for chunk in chunks:
                if len(chunk) <= self.max_chunk_length:
                    new_chunks.append(chunk)
                    continue
                
                # Split by pattern
                split_chunks = re.split(pattern, chunk)
                split_chunks = [c.strip() for c in split_chunks if c.strip()]
                
                # Handle chunks that are still too long
                for split_chunk in split_chunks:
                    if len(split_chunk) <= self.max_chunk_length:
                        new_chunks.append(split_chunk)
                    else:
                        # Further split by sentences
                        sentence_chunks = self.chunk_by_sentences(split_chunk)
                        new_chunks.extend(sentence_chunks)
            
            chunks = new_chunks
        
        return chunks
    
    def chunk_youtube_content(self, content: str, transcript: str = "", description: str = "") -> List[str]:
        """Chunk YouTube-specific content (description + transcript)."""
        chunks = []
        
        # Add description as first chunk if available
        if description:
            description_chunks = self.chunk_by_paragraph(description)
            chunks.extend(description_chunks)
        
        # Add transcript chunks
        if transcript:
            # Split transcript by timestamp or speaker changes if possible
            transcript_chunks = self._chunk_transcript(transcript)
            chunks.extend(transcript_chunks)
        
        # If no transcript, chunk the general content
        if not transcript and content:
            content_chunks = self.chunk_by_paragraph(content)
            chunks.extend(content_chunks)
        
        return chunks
    
    def _chunk_transcript(self, transcript: str) -> List[str]:
        """Chunk transcript content, trying to preserve speaker segments."""
        if not transcript:
            return []
        
        # Look for speaker change patterns
        speaker_patterns = [
            r'\n(?=[A-Z][a-z]+:)',     # Speaker: text
            r'\n(?=\d+:\d+)',          # Timestamp
            r'\n(?=Speaker \d+:)',     # Speaker 1:, Speaker 2:
        ]
        
        for pattern in speaker_patterns:
            if re.search(pattern, transcript):
                # Split by speaker changes
                speaker_chunks = re.split(pattern, transcript)
                speaker_chunks = [c.strip() for c in speaker_chunks if c.strip()]
                
                # Further chunk if segments are too long
                final_chunks = []
                for chunk in speaker_chunks:
                    if len(chunk) <= self.max_chunk_length:
                        final_chunks.append(chunk)
                    else:
                        # Split by sentences
                        sentence_chunks = self.chunk_by_sentences(chunk)
                        final_chunks.extend(sentence_chunks)
                
                return final_chunks
        
        # If no speaker patterns found, use regular paragraph chunking
        return self.chunk_by_paragraph(transcript)
    
    def chunk_medical_content(self, content: str) -> List[str]:
        """Chunk medical/academic content with special handling."""
        if not content:
            return []
        
        # Look for medical document structure
        medical_patterns = [
            r'\n(?=Abstract[:\s])',
            r'\n(?=Introduction[:\s])',
            r'\n(?=Methods[:\s])',
            r'\n(?=Results[:\s])',
            r'\n(?=Discussion[:\s])',
            r'\n(?=Conclusion[:\s])',
            r'\n(?=Background[:\s])',
            r'\n(?=Objective[:\s])',
        ]
        
        # Try to split by medical sections
        for pattern in medical_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                sections = re.split(pattern, content, flags=re.IGNORECASE)
                sections = [s.strip() for s in sections if s.strip()]
                
                chunks = []
                for section in sections:
                    if len(section) <= self.max_chunk_length:
                        chunks.append(section)
                    else:
                        # Further split by paragraphs
                        para_chunks = self.chunk_by_paragraph(section)
                        chunks.extend(para_chunks)
                
                return chunks
        
        # Fall back to regular chunking
        return self.chunk_by_paragraph(content)
    
    def create_chunks(self, source_data: Dict) -> List[str]:
        """Create appropriate chunks based on source type."""
        content = source_data.get('raw_content', '')
        source_type = source_data.get('source_type', '')
        
        if not content:
            return []
        
        # Choose chunking strategy based on source type
        if source_type == 'youtube':
            transcript = source_data.get('transcript', '')
            description = source_data.get('description', '')
            return self.chunk_youtube_content(content, transcript, description)
        
        elif source_type == 'pubmed':
            return self.chunk_medical_content(content)
        
        else:  # blog or other
            # Try semantic chunking first, fall back to paragraph
            semantic_chunks = self.chunk_by_semantic_units(content)
            
            # If semantic chunking didn't work well, use paragraph chunking
            if len(semantic_chunks) == 1 and len(semantic_chunks[0]) > self.max_chunk_length:
                return self.chunk_by_paragraph(content)
            
            return semantic_chunks
    
    def get_chunk_metadata(self, chunks: List[str], source_data: Dict) -> List[Dict]:
        """Get metadata for each chunk."""
        chunk_metadata = []
        
        for i, chunk in enumerate(chunks):
            metadata = {
                'chunk_id': i,
                'chunk_text': chunk,
                'chunk_length': len(chunk),
                'word_count': len(chunk.split()),
                'source_url': source_data.get('source_url', ''),
                'source_type': source_data.get('source_type', ''),
                'chunk_position': i + 1,
                'total_chunks': len(chunks)
            }
            chunk_metadata.append(metadata)
        
        return chunk_metadata
    
    def optimize_chunk_size(self, content: str, target_chunk_count: int = 5) -> int:
        """Optimize chunk size based on content length and target chunk count."""
        if not content:
            return self.max_chunk_length
        
        content_length = len(content)
        
        if target_chunk_count <= 0:
            return self.max_chunk_length
        
        # Calculate optimal chunk size
        optimal_size = content_length // target_chunk_count
        
        # Ensure it's within reasonable bounds
        min_size = 200
        max_size = 1000
        
        return max(min_size, min(max_size, optimal_size))
    
    def analyze_chunks(self, chunks: List[str]) -> Dict:
        """Analyze chunk statistics."""
        if not chunks:
            return {
                'total_chunks': 0,
                'total_length': 0,
                'average_chunk_length': 0,
                'min_chunk_length': 0,
                'max_chunk_length': 0
            }
        
        chunk_lengths = [len(chunk) for chunk in chunks]
        word_counts = [len(chunk.split()) for chunk in chunks]
        
        return {
            'total_chunks': len(chunks),
            'total_length': sum(chunk_lengths),
            'average_chunk_length': sum(chunk_lengths) / len(chunk_lengths),
            'min_chunk_length': min(chunk_lengths),
            'max_chunk_length': max(chunk_lengths),
            'average_word_count': sum(word_counts) / len(word_counts),
            'min_word_count': min(word_counts),
            'max_word_count': max(word_counts)
        }


if __name__ == "__main__":
    # Test the content chunker
    chunker = ContentChunker(max_chunk_length=300, overlap=30)
    
    # Test content
    test_content = """
    This is the first paragraph of the test content. It contains multiple sentences to demonstrate how the chunking algorithm works. The content should be split into meaningful chunks that preserve context while staying within the specified length limits.
    
    This is the second paragraph. It discusses different aspects of content chunking and why it's important for processing large documents. Proper chunking ensures that no important information is lost while making the content more manageable for analysis.
    
    The third paragraph explores various strategies for intelligent content segmentation. These include paragraph-based chunking, sentence-based chunking, and semantic unit chunking. Each approach has its own advantages and use cases depending on the type of content being processed.
    
    Finally, this fourth paragraph concludes our discussion on content chunking. It summarizes the key points and provides recommendations for choosing the right chunking strategy for different types of documents and applications.
    """
    
    # Test different chunking methods
    print("Paragraph Chunks:")
    para_chunks = chunker.chunk_by_paragraph(test_content)
    for i, chunk in enumerate(para_chunks):
        print(f"Chunk {i+1}: {len(chunk)} chars - {chunk[:100]}...")
    
    print("\nSentence Chunks:")
    sent_chunks = chunker.chunk_by_sentences(test_content)
    for i, chunk in enumerate(sent_chunks):
        print(f"Chunk {i+1}: {len(chunk)} chars - {chunk[:100]}...")
    
    print("\nChunk Analysis:")
    analysis = chunker.analyze_chunks(para_chunks)
    print(f"Analysis: {analysis}")
    
    # Test with source data
    test_source = {
        'source_url': 'https://example.com/test',
        'source_type': 'blog',
        'raw_content': test_content
    }
    
    chunks = chunker.create_chunks(test_source)
    metadata = chunker.get_chunk_metadata(chunks, test_source)
    
    print(f"\nCreated {len(chunks)} chunks")
    print(f"First chunk metadata: {metadata[0]}")
