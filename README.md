# Data Scraping & Content Processing Pipeline

## Overview
This project is a modular data scraping pipeline that collects content from:
- Blogs
- YouTube
- PubMed

It processes data using:
- Topic tagging (NLP)
- Trust scoring
- Content chunking

---

## Project Structure

```
data-scraper-assignment/
│
├── scraper/        → Data collection  
│   ├── blog_scraper.py
│   ├── youtube_scraper.py
│   └── pubmed_scraper.py
│
├── utils/          → NLP + chunking  
│   ├── tagging.py
│   └── chunking.py
│
├── scoring/        → Trust scoring  
│   └── trust_score.py
│
├── output/         → Auto-generated results
│   └── results.json
│
├── config.py       → Input configuration  
├── .env.example    → Environment variables template
├── main.py         → Pipeline controller  
├── requirements.txt
└── README.md
```

---

## Setup Instructions

1. Clone repo:
```bash
git clone <your-repo-link>
cd data-scraper-assignment
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Download NLTK data:
```bash
python -m nltk.downloader punkt stopwords
```

4. Configure environment (optional):
```bash
cp .env.example .env
# Edit .env with your API keys
```

---

## How to Run

```bash
python main.py
```

Choose:
1 → Enter a topic (recommended)
2 → Enter custom URLs (optional)

---

## Output

Results are stored in:
```
output/results.json
output/summary_statistics.json
```

Sample output format:
```json
{
  "source_url": "https://example.com/article",
  "source_type": "blog",
  "author": "Author Name",
  "published_date": "2023-12-01",
  "language": "en",
  "region": "United States",
  "topic_tags": ["AI", "Healthcare", "Technology"],
  "trust_score": 0.875,
  "content_chunks": [
    "First content chunk...",
    "Second content chunk..."
  ],
  "raw_content": "Full raw content...",
  "title": "Article Title",
  "processed_at": "2023-12-01T10:30:00"
}
```

---

## Features

✔ Multi-source scraping  
✔ NLP-based topic tagging  
✔ Trust scoring system  
✔ Content chunking  
✔ Clean modular architecture  
✔ Error handling & retry logic  
✔ CLI support with arguments  
✔ Environment variable support  
✔ Progress logging  

---

## Configuration

Edit `config.py` to customize:
- Blog URLs to scrape
- YouTube search queries  
- PubMed search queries
- Output file paths

---

## Error Handling

The pipeline includes:
- Network error handling
- API error recovery
- Graceful degradation
- Detailed error logging
- Progress indicators

---

## Notes

- YouTube scraping may be limited due to dynamic content
- Use YouTube Data API for reliable access
- Modular design allows easy extension
- All errors are logged and handled gracefully

---

## Development

### Adding New Sources
1. Create scraper in `scraper/` folder
2. Follow the existing interface
3. Import and use in `main.py`

### Custom Topics
Edit `utils/tagging.py` to add new topic categories and keywords.

---

## 🔥 FINAL CHECKLIST

Before submitting:

- [ ] Delete venv/ folder
- [ ] Add .gitignore
- [ ] Test with real URLs
- [ ] Verify error handling
- [ ] Check output format
- [ ] Test CLI arguments
- [ ] Validate environment variables
