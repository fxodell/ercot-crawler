#!/usr/bin/env python3
"""
Practical example script for using ERCOT Crawler with upload functionality.
This demonstrates real-world usage patterns.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ercot_crawler import ERCOTScraper, Config
from ercot_crawler.api_client import ERCOTAPIClient


def crawl_and_upload_current_year():
    """Example: Crawl current year data and upload to server."""
    print("🔄 Crawling current year ERCOT data...")
    
    # Setup configuration
    config = Config()
    config.output_dir = Path("./data")
    config.delay_between_requests = 1.0  # Be polite
    
    # Initialize scraper
    scraper = ERCOTScraper(config)
    
    try:
        # Crawl current year only
        result = scraper.crawl_all(years=['current'])
        print(f"✅ Crawl complete: {result['files_processed']} files, {result['total_records']} records")
        
        # Example upload configuration
        upload_config = {
            'base_url': 'https://your-api-server.com',
            'api_key': os.getenv('ERCOT_API_KEY'),  # Set this environment variable
            'batch_size': 25,
            'delay_between_batches': 0.5
        }
        
        if upload_config['api_key']:
            print("📤 Uploading to server...")
            
            # Initialize API client
            client = ERCOTAPIClient(
                base_url=upload_config['base_url'],
                api_key=upload_config['api_key']
            )
            
            # Upload the crawled data
            upload_result = client.upload_directory(
                directory=config.output_dir / "chunks",
                batch_size=upload_config['batch_size'],
                delay_between_batches=upload_config['delay_between_batches']
            )
            
            if upload_result:
                print("✅ Upload successful!")
            else:
                print("❌ Upload failed")
        else:
            print("⚠️  No API key provided - skipping upload")
            print("   Set ERCOT_API_KEY environment variable to enable uploads")
            
    except Exception as e:
        print(f"❌ Error: {e}")


def upload_existing_data():
    """Example: Upload already-crawled data to server."""
    print("📤 Uploading existing ERCOT data...")
    
    # Check for existing data
    data_dir = Path("./data/chunks")
    if not data_dir.exists():
        print("❌ No data directory found. Run crawler first.")
        return
    
    jsonl_files = list(data_dir.glob("*.jsonl"))
    if not jsonl_files:
        print("❌ No JSONL files found. Run crawler first.")
        return
    
    print(f"📁 Found {len(jsonl_files)} JSONL files to upload")
    
    # Upload configuration from environment variables
    api_url = os.getenv('ERCOT_API_URL', 'https://your-api-server.com')
    api_key = os.getenv('ERCOT_API_KEY')
    username = os.getenv('ERCOT_USERNAME')
    password = os.getenv('ERCOT_PASSWORD')
    
    if not any([api_key, username]):
        print("❌ No authentication provided!")
        print("   Set ERCOT_API_KEY or ERCOT_USERNAME/ERCOT_PASSWORD environment variables")
        return
    
    try:
        # Initialize client with available authentication
        if api_key:
            client = ERCOTAPIClient(base_url=api_url, api_key=api_key)
            print(f"🔑 Using API key authentication")
        else:
            client = ERCOTAPIClient(base_url=api_url, username=username, password=password)
            print(f"🔑 Using username/password authentication")
        
        # Upload the data
        result = client.upload_directory(data_dir)
        
        if result:
            print("✅ Upload successful!")
        else:
            print("❌ Upload failed")
            
    except Exception as e:
        print(f"❌ Upload error: {e}")


def monitor_and_upload():
    """Example: Continuous monitoring and uploading."""
    print("🔄 Starting continuous monitoring mode...")
    print("This would typically run as a scheduled job or daemon")
    
    # This is a template for a monitoring script
    config_template = """
    # Example cron job for daily uploads:
    # 0 2 * * * /path/to/python /path/to/this/script.py
    
    import schedule
    import time
    
    def daily_crawl_and_upload():
        # Crawl latest data
        scraper = ERCOTScraper(Config())
        result = scraper.crawl_all(years=['current'])
        
        # Upload to server
        client = ERCOTAPIClient(
            base_url=os.getenv('ERCOT_API_URL'),
            api_key=os.getenv('ERCOT_API_KEY')
        )
        client.upload_directory('./data/chunks')
    
    # Schedule daily at 2 AM
    schedule.every().day.at("02:00").do(daily_crawl_and_upload)
    
    while True:
        schedule.run_pending()
        time.sleep(60)
    """
    
    print(config_template)


def main():
    """Main function with usage examples."""
    print("ERCOT Crawler - Upload Examples")
    print("=" * 50)
    print()
    print("Choose an example:")
    print("1. Crawl current year and upload")
    print("2. Upload existing data")
    print("3. Show monitoring setup")
    print("4. Show environment variable setup")
    print()
    
    try:
        choice = input("Enter choice (1-4): ").strip()
        
        if choice == "1":
            crawl_and_upload_current_year()
        elif choice == "2":
            upload_existing_data()
        elif choice == "3":
            monitor_and_upload()
        elif choice == "4":
            show_environment_setup()
        else:
            print("Invalid choice")
            
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Error: {e}")


def show_environment_setup():
    """Show how to configure environment variables."""
    print("🔧 Environment Variable Setup")
    print("=" * 40)
    print()
    print("Required environment variables:")
    print()
    print("# Server configuration")
    print("export ERCOT_API_URL='https://your-api-server.com'")
    print()
    print("# Authentication - use either API key OR username/password")
    print("export ERCOT_API_KEY='your-api-key-here'")
    print("# OR")
    print("export ERCOT_USERNAME='your-username'")
    print("export ERCOT_PASSWORD='your-password'")
    print()
    print("# Optional settings")
    print("export ERCOT_BATCH_SIZE='25'")
    print("export ERCOT_UPLOAD_DELAY='0.5'")
    print()
    print("You can add these to your ~/.zshrc or ~/.bashrc file for persistence.")
    print()
    print("Test your setup:")
    print("  python examples/usage_examples.py")


if __name__ == "__main__":
    main()
