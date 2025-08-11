"""Command-line interface for ERCOT Crawler."""

import argparse
import sys
from pathlib import Path

from .config.settings import Config
from .core.scraper import ERCOTScraper


def create_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="ERCOT Nodal Operating Guides Scraper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Crawl current guides and recent years
  ercot-crawler --out ./data --current --years 2024 2025
  
  # Enable OCR for image-based PDFs
  ercot-crawler --out ./data --current --ocr
  
  # Crawl only PDFs with custom chunk size
  ercot-crawler --out ./data --current --only-types .pdf --max-chars 2000
  
  # Use custom delay and user agent
  ercot-crawler --out ./data --current --delay 1.5 --user-agent "MyBot/1.0"
        """
    )
    
    # Required arguments
    parser.add_argument(
        "--out", 
        required=True, 
        type=Path,
        help="Output directory for downloaded and processed files"
    )
    
    # Source selection
    source_group = parser.add_argument_group("Source Selection")
    source_group.add_argument(
        "--current", 
        action="store_true",
        help="Scrape the current Nodal Operating Guides page"
    )
    source_group.add_argument(
        "--years", 
        nargs="*", 
        metavar="YEAR",
        help="Library years to scrape (e.g., 2023 2024 2025)"
    )
    
    # Processing options
    processing_group = parser.add_argument_group("Processing Options")
    processing_group.add_argument(
        "--max-chars", 
        type=int, 
        default=4000,
        help="Maximum characters per chunk for non-PDF content (default: 4000)"
    )
    processing_group.add_argument(
        "--overlap", 
        type=int, 
        default=400,
        help="Character overlap between chunks for non-PDF content (default: 400)"
    )
    processing_group.add_argument(
        "--ocr", 
        action="store_true",
        help="Enable OCR for image-based PDFs (requires ocrmypdf and tesseract)"
    )
    processing_group.add_argument(
        "--only-types", 
        nargs="*", 
        metavar="EXT",
        help="Restrict to specific file extensions (e.g., --only-types .pdf .docx)"
    )
    
    # Network options
    network_group = parser.add_argument_group("Network Options")
    network_group.add_argument(
        "--delay", 
        type=float, 
        default=0.8,
        help="Delay between HTTP requests in seconds (default: 0.8)"
    )
    network_group.add_argument(
        "--timeout", 
        type=int, 
        default=30,
        help="HTTP request timeout in seconds (default: 30)"
    )
    network_group.add_argument(
        "--retries", 
        type=int, 
        default=4,
        help="Number of retry attempts for failed requests (default: 4)"
    )
    network_group.add_argument(
        "--user-agent", 
        type=str,
        help="Custom User-Agent string for HTTP requests"
    )
    network_group.add_argument(
        "--no-robots", 
        action="store_true",
        help="Ignore robots.txt restrictions (use responsibly)"
    )
    
    # Upload options
    upload_group = parser.add_argument_group("Upload Options")
    upload_group.add_argument(
        "--upload-url",
        type=str,
        help="API URL to upload results to after crawling"
    )
    upload_group.add_argument(
        "--api-key",
        type=str,
        help="API key for server authentication"
    )
    upload_group.add_argument(
        "--username",
        type=str,
        help="Username for server authentication (alternative to API key)"
    )
    upload_group.add_argument(
        "--password",
        type=str,
        help="Password for server authentication (use with username)"
    )
    upload_group.add_argument(
        "--upload-batch-size",
        type=int,
        default=100,
        help="Number of records per upload batch (default: 100)"
    )
    upload_group.add_argument(
        "--upload-delay",
        type=float,
        default=0.5,
        help="Delay between upload requests in seconds (default: 0.5)"
    )
    
    return parser


def validate_args(args: argparse.Namespace) -> None:
    """Validate command-line arguments."""
    # Check that at least one source is specified
    if not args.current and not args.years:
        print("Error: Must specify at least one source (--current or --years)")
        sys.exit(1)
    
    # Validate years format
    if args.years:
        for year in args.years:
            try:
                year_int = int(year)
                if year_int < 2000 or year_int > 2030:
                    print(f"Warning: Year {year} seems unusual")
            except ValueError:
                print(f"Error: Invalid year format: {year}")
                sys.exit(1)
    
    # Validate file extensions
    if args.only_types:
        for ext in args.only_types:
            if not ext.startswith('.'):
                print(f"Error: File extension must start with '.': {ext}")
                sys.exit(1)


def create_config_from_args(args: argparse.Namespace) -> Config:
    """Create a Config object from parsed command-line arguments."""
    # Start with environment-based config
    config = Config.from_env()
    
    # Override with command-line arguments
    config.output_dir = args.out.resolve()
    config.crawl_current = args.current
    config.library_years = args.years or []
    config.max_chars = args.max_chars
    config.overlap = args.overlap
    config.enable_ocr = args.ocr
    config.delay = args.delay
    config.timeout = args.timeout
    config.retries = args.retries
    config.obey_robots = not args.no_robots
    
    if args.user_agent:
        config.user_agent = args.user_agent
    
    if args.only_types:
        config.allowed_extensions = {ext.lower() for ext in args.only_types}
    
    return config


def main() -> None:
    """Main entry point for the CLI."""
    parser = create_parser()
    args = parser.parse_args()
    
    # Validate arguments
    validate_args(args)
    
    # Create configuration
    config = create_config_from_args(args)
    
    try:
        # Run scraper
        scraper = ERCOTScraper(config)
        scraper.scrape()
        
        # Upload results if configured
        if args.upload_url:
            print("Uploading results to server...")
            from .api_client import ERCOTAPIClient
            
            # Create client with enhanced options
            client = ERCOTAPIClient(
                api_base_url=args.upload_url,
                api_key=args.api_key,
                username=args.username,
                password=args.password,
                delay=args.upload_delay
            )
            
            # Check server before uploading
            if client.check_server_health():
                results = client.upload_crawl_results(config.output_dir)
                print(f"Upload complete: {results['uploaded']} successful, {results['failed']} failed")
                
                # Upload summary
                summary = client.upload_summary(config.output_dir)
                if summary:
                    print(f"Uploaded summary: {summary['total_records']} records from {summary['total_files']} files")
            else:
                print(f"Error: Server at {args.upload_url} is not accessible")
        
    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
