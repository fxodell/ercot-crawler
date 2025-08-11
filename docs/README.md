# ERCOT Crawler Documentation

## Table of Contents

1. [Installation](#installation)
2. [Configuration](#configuration)
3. [Usage](#usage)
4. [Output Format](#output-format)
5. [API Reference](#api-reference)
6. [Development](#development)
7. [Troubleshooting](#troubleshooting)

## Installation

### Quick Install

```bash
# Clone the repository
git clone <repository-url>
cd ercot_crawler

# Run setup script (recommended)
./setup.sh
```

### Manual Install

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### OCR Support (Optional)

For OCR functionality with image-based PDFs:

```bash
# macOS
brew install tesseract
pip install ocrmypdf

# Ubuntu/Debian
sudo apt-get install tesseract-ocr
pip install ocrmypdf

# Windows
# Download Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki
pip install ocrmypdf
```

## Configuration

### Command Line Options

```bash
ercot-crawler --help
```

**Required Arguments:**
- `--out DIR`: Output directory for results

**Source Selection:**
- `--current`: Scrape current guides page
- `--years Y1 Y2 ...`: Scrape library years (e.g., 2023 2024 2025)

**Processing Options:**
- `--max-chars N`: Chunk size for non-PDF content (default: 4000)
- `--overlap N`: Character overlap between chunks (default: 400)
- `--ocr`: Enable OCR for image-based PDFs
- `--only-types EXT ...`: Restrict file types (e.g., `.pdf .docx`)

**Network Options:**
- `--delay SEC`: Delay between requests (default: 0.8)
- `--timeout SEC`: Request timeout (default: 30)
- `--retries N`: Retry attempts (default: 4)
- `--user-agent UA`: Custom user agent string
- `--no-robots`: Ignore robots.txt (use responsibly)

### Environment Variables

You can set configuration via environment variables:

```bash
export ERCOT_OUTPUT_DIR="./data"
export ERCOT_MAX_CHARS="2000"
export ERCOT_OVERLAP="200"
export ERCOT_ENABLE_OCR="true"
export ERCOT_DELAY="1.0"
export ERCOT_USER_AGENT="MyBot/1.0"
```

### Configuration File

Create a Python configuration:

```python
from ercot_crawler import Config

config = Config()
config.output_dir = Path("./custom_output")
config.crawl_current = True
config.library_years = ["2024", "2025"]
config.enable_ocr = True
config.max_chars = 2000
```

## Usage

### Basic Usage

```bash
# Crawl current guides only
ercot-crawler --out ./data --current

# Crawl specific years
ercot-crawler --out ./data --years 2024 2025

# Crawl both current and historical
ercot-crawler --out ./data --current --years 2023 2024 2025
```

### Advanced Usage

```bash
# Enable OCR for image-based PDFs
ercot-crawler --out ./data --current --ocr

# Only process PDFs with smaller chunks
ercot-crawler --out ./data --current --only-types .pdf --max-chars 2000

# Custom network settings
ercot-crawler --out ./data --current --delay 1.5 --timeout 60 --retries 6

# Ignore robots.txt (use carefully)
ercot-crawler --out ./data --current --no-robots
```

### Programmatic Usage

```python
from pathlib import Path
from ercot_crawler import ERCOTScraper, Config

# Create configuration
config = Config()
config.output_dir = Path("./data")
config.crawl_current = True
config.library_years = ["2024"]

# Run scraper
scraper = ERCOTScraper(config)
scraper.scrape()
```

### Batch Processing

```bash
# Process multiple years efficiently
for year in 2020 2021 2022 2023 2024 2025; do
    ercot-crawler --out "./data/$year" --years "$year"
done

# Merge all JSONL files for RAG upload
find ./data -name "*.jsonl" -exec cat {} \; > combined_ercot_data.jsonl
```

## Output Format

### Directory Structure

```
output_directory/
├── raw/                 # Original downloaded files
│   ├── document1.pdf
│   ├── guide2.docx
│   └── archive.zip      # And extracted contents
├── processed/           # Human-readable Markdown
│   ├── document1.md
│   └── guide2.md
├── chunks/             # RAG-ready JSONL files
│   ├── document1.jsonl
│   └── guide2.jsonl
└── manifest.csv        # Processing inventory
```

### JSONL Schema

Each JSONL file contains one JSON object per line:

```json
{
  "text": "Document content chunk or PDF page text",
  "metadata": {
    "source": "filename.pdf",
    "page": 1
  }
}
```

**Fields:**
- `text`: The actual content (page text for PDFs, chunk for other formats)
- `metadata.source`: Original filename from ERCOT
- `metadata.page`: Page number (PDF) or chunk index (other formats)

### Manifest CSV

The `manifest.csv` file contains processing metadata:

| Column | Description |
|--------|-------------|
| title | Document title from ERCOT |
| url | Source URL |
| local_file | Path to downloaded file |
| processed_file | Path to Markdown file |
| jsonl_file | Path to JSONL file |
| mime_type | Document MIME type |
| effective_date | Extracted effective date |
| hash | SHA-256 hash of original file |
| record_count | Number of JSONL records |
| processed_at | Processing timestamp |

## API Reference

### Core Classes

#### `ERCOTScraper`

Main scraper class for orchestrating the crawling process.

```python
from ercot_crawler import ERCOTScraper, Config

config = Config()
scraper = ERCOTScraper(config)
scraper.scrape()
```

#### `Config`

Configuration management class.

```python
from ercot_crawler import Config

# Create with defaults
config = Config()

# Create from environment
config = Config.from_env()

# Customize settings
config.output_dir = Path("./data")
config.crawl_current = True
config.enable_ocr = True
```

#### Document Converters

- `PDFConverter`: Handles PDF documents with optional OCR
- `OfficeConverter`: Handles DOC/DOCX files using mammoth
- `TextConverter`: Handles plain text files
- `GenericConverter`: Fallback for unknown file types

### Utility Functions

```python
from ercot_crawler.utils import (
    safe_filename,      # Sanitize filenames
    file_sha256,        # Calculate file hash
    chunk_text,         # Split text into chunks
    guess_effective_date # Extract dates from text
)
```

## Development

### Setup Development Environment

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Setup pre-commit hooks
pre-commit install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/ercot_crawler

# Run specific test file
pytest tests/test_scraper.py
```

### Code Quality

```bash
# Format code
black src/ tests/
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Project Structure

```
src/ercot_crawler/
├── __init__.py         # Package exports
├── main.py            # CLI entry point
├── core/              # Core functionality
│   ├── scraper.py     # Main scraper logic
│   ├── downloader.py  # File download handling
│   └── processor.py   # Document processing
├── converters/        # Document converters
│   ├── base.py        # Base converter interface
│   ├── pdf.py         # PDF processing
│   ├── office.py      # DOC/DOCX processing
│   └── text.py        # Text file processing
├── utils/             # Utility functions
│   ├── files.py       # File operations
│   ├── network.py     # Network utilities
│   └── text.py        # Text processing
└── config/            # Configuration management
    └── settings.py    # Config class
```

## Troubleshooting

### Common Issues

#### Import Errors

```bash
# Missing dependencies
pip install -r requirements.txt

# Package not installed
pip install -e .
```

#### OCR Issues

```bash
# Tesseract not found
# macOS: brew install tesseract
# Linux: sudo apt-get install tesseract-ocr

# ocrmypdf issues
pip install --upgrade ocrmypdf
```

#### Network Issues

```bash
# Robots.txt blocking
ercot-crawler --no-robots --out ./data --current

# Timeout issues
ercot-crawler --timeout 60 --retries 10 --out ./data --current

# Rate limiting
ercot-crawler --delay 2.0 --out ./data --current
```

#### Memory Issues

```bash
# Large files causing memory issues
ercot-crawler --max-chars 1000 --out ./data --current

# Process fewer files at once
ercot-crawler --only-types .pdf --out ./data --current
```

### Debugging

Enable verbose logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Check output files:

```bash
# Verify downloads
ls -la data/raw/

# Check processing results
head -n 5 data/chunks/*.jsonl

# Review manifest
csv -t data/manifest.csv | head
```

### Performance Tips

1. **Use appropriate chunk sizes**: Smaller chunks (1000-2000 chars) for fine-grained RAG, larger chunks (4000-8000 chars) for context-heavy applications.

2. **Enable OCR selectively**: Only use `--ocr` when needed, as it's computationally expensive.

3. **Respect rate limits**: Use appropriate `--delay` values to avoid overwhelming ERCOT's servers.

4. **Process incrementally**: Use `--years` to process specific years rather than everything at once.

5. **Monitor output size**: Large document collections can generate significant output.

### Getting Help

1. Check this documentation
2. Review the examples in `examples/`
3. Run with `--help` for CLI options
4. Check the issue tracker for known problems
5. Enable debug logging for detailed output
