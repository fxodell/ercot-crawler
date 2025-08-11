"""Example usage of ERCOT Crawler as a library."""

from pathlib import Path
from ercot_crawler import ERCOTScraper, Config


def basic_example():
    """Basic usage example."""
    # Create configuration
    config = Config()
    config.output_dir = Path("./data/ercot_output")
    config.crawl_current = True
    config.library_years = ["2024", "2025"]
    config.enable_ocr = False  # Set to True if you have ocrmypdf installed
    
    # Run scraper
    scraper = ERCOTScraper(config)
    scraper.scrape()
    
    print(f"Scraping complete! Check {config.output_dir} for results.")


def advanced_example():
    """Advanced usage with custom settings."""
    # Start with environment-based configuration
    config = Config.from_env()
    
    # Customize settings
    config.output_dir = Path("./data/custom_output")
    config.crawl_current = True
    config.library_years = ["2023", "2024", "2025"]
    config.max_chars = 2000  # Smaller chunks
    config.overlap = 200
    config.delay = 1.0  # More polite delay
    config.allowed_extensions = {".pdf", ".docx"}  # Only PDFs and DOCX
    config.enable_ocr = True  # Enable OCR if available
    
    # Run scraper
    scraper = ERCOTScraper(config)
    scraper.scrape()
    
    # Process results
    output_dir = config.output_dir
    print(f"\nResults saved to: {output_dir}")
    print(f"Raw files: {output_dir / 'raw'}")
    print(f"Processed markdown: {output_dir / 'processed'}")
    print(f"RAG-ready JSONL: {output_dir / 'chunks'}")
    print(f"Manifest: {output_dir / 'manifest.csv'}")


def programmatic_processing():
    """Example of processing specific documents programmatically."""
    from ercot_crawler.core.processor import DocumentProcessor
    from ercot_crawler.config.settings import Config
    
    config = Config()
    processor = DocumentProcessor(config)
    
    # Process a single document
    file_path = Path("path/to/document.pdf")
    if file_path.exists():
        output_dirs = config.ensure_output_dirs()
        
        metadata = processor.process_document(
            file_path=file_path,
            source_url="https://example.com/document.pdf",
            title="Sample Document",
            effective_date="2024-01-01",
            output_dirs=output_dirs
        )
        
        print(f"Processed: {metadata['title']}")
        print(f"Records created: {metadata['record_count']}")
        print(f"Output file: {metadata['jsonl_file']}")


if __name__ == "__main__":
    print("ERCOT Crawler Examples")
    print("======================")
    
    print("\n1. Running basic example...")
    basic_example()
    
    print("\n2. Running advanced example...")
    advanced_example()
    
    print("\n3. Programmatic processing example...")
    # programmatic_processing()  # Uncomment if you have a test file
