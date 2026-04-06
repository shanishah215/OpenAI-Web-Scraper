# Web Scraper and Content Generator API

## Features

- **Web Scraping**: Extract title, description, full text, images, and metadata from any URL
- **Content Generation**: Use OpenAI GPT-4o to create engaging posts from scraped content
- **Structured Output**: Get well-organized content with distinct sections
- **Async Processing**: Handle multiple requests efficiently
- **Chrome WebDriver**: Reliable scraping with Selenium
- **Image Extraction**: Capture relevant images while filtering out ads and tracking pixels
- **Metadata Extraction**: Extract author, publish date, tags, tables, and language information

## Prerequisites

- Python 3.12+
- OpenAI API key

## Installation

1. Install dependencies:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Set your OpenAI API key as an environment variable:

```bash
export OPENAI_API_KEY="your-openai-api-key-here"
```

## Usage

### Starting the Server

Run the FastAPI server:

```bash
python main.py
```

The server will start on `http://localhost:8000`

For development with auto-reload:

```bash
uvicorn main:app --reload
```

### API Endpoints

#### GET /

Returns a welcome message.

**Response:**

```json
{
  "message": "URL Scraper and Content Generator API"
}
```

#### POST /scrape

Scrapes a URL and generates new content using GPT-4o.

**Request Body:**

```json
{
  "url": "https://example.com/article"
}
```

**Response:**

```json
{
  "title": "Generated engaging title",
  "intro": "An engaging introduction paragraph",
  "body": "Rephrased and expanded content based on the original",
  "highlights": ["Key point 1", "Key point 2", "Key point 3"],
  "conclusion": "A compelling conclusion"
}
```

### Example Usage

**Using curl:**

```bash
curl -X POST "http://localhost:8000/scrape" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'
```

## Configuration

### Scraper Settings

The scraper can be configured in `scrapper.py`:

- `chunk_size`: Maximum characters per text chunk (default: 3000)
- `headless`: Run Chrome in headless mode (default: True)
- `timeout`: Page load timeout in seconds (default: 15)
- `extract_images`: Whether to extract image URLs (default: True)

### API Documentation

Once the server is running, visit:

- Interactive API docs: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`
