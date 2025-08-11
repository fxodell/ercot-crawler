#!/usr/bin/env python3
"""
Simple example of using ERCOT Crawler with upload functionality.
"""

import os
from pathlib import Path

# Example usage scenarios
print("🚀 ERCOT Crawler Upload Examples")
print("=" * 50)

print("\n1. 📡 Basic Upload with API Key:")
print("   ercot-crawler --out ./data --current --years 2024 \\")
print("     --upload-url https://your-api.com \\")
print("     --api-key your_secret_key")

print("\n2. 🔐 Upload with Username/Password:")
print("   ercot-crawler --out ./data --current --years 2024 \\")
print("     --upload-url https://your-api.com \\")
print("     --username your_username \\")
print("     --password your_password")

print("\n3. ⚙️ Custom Upload Settings:")
print("   ercot-crawler --out ./data --current --years 2024 \\")
print("     --upload-url https://your-api.com \\")
print("     --api-key your_key \\")
print("     --upload-batch-size 50 \\")
print("     --upload-delay 1.0")

print("\n4. 🌍 Environment Variables:")
print("   export ERCOT_API_URL='https://your-api.com'")
print("   export ERCOT_API_KEY='your_secret_key'")
print("   ercot-crawler --out ./data --current --upload-url $ERCOT_API_URL --api-key $ERCOT_API_KEY")

print("\n5. 🐍 Programmatic Usage:")
print("""
from pathlib import Path
from ercot_crawler import ERCOTScraper, Config
from ercot_crawler.api_client import ERCOTAPIClient

# Run crawler
config = Config()
config.output_dir = Path('./data')
config.crawl_current = True

scraper = ERCOTScraper(config)
scraper.scrape()

# Upload results
client = ERCOTAPIClient(
    api_base_url='https://your-api.com',
    api_key='your_secret_key',
    delay=0.5
)

if client.check_server_health():
    results = client.upload_crawl_results(config.output_dir)
    print(f"Upload: {results['uploaded']} successful, {results['failed']} failed")
""")

print("\n📋 API Endpoints Expected by Client:")
print("   GET  /health or /api/health        - Server health check")
print("   POST /api/v1/documents             - Upload single batch")
print("   POST /api/v1/documents/batch       - Upload large batches")
print("   POST /api/v1/crawl-summary         - Upload session summary")
print("   POST /auth/login                   - Authentication (if using username/password)")

print("\n📊 Upload Data Format:")
print("""
{
  "metadata": {
    "title": "Document Title",
    "url": "https://ercot.com/doc.pdf",
    "source_file": "doc.pdf",
    "record_count": 150,
    "batch_number": 1,
    "total_batches": 3
  },
  "records": [
    {
      "text": "Document content here...",
      "metadata": {
        "source": "doc.pdf",
        "page": 1
      }
    }
  ]
}
""")

print("\n🔧 Test Your Setup:")
if Path('./data/chunks').exists():
    jsonl_files = list(Path('./data/chunks').glob('*.jsonl'))
    if jsonl_files:
        print(f"   ✅ Found {len(jsonl_files)} JSONL files ready for upload")
        
        total_records = 0
        for f in jsonl_files[:3]:  # Check first 3 files
            with f.open('r') as file:
                records = sum(1 for line in file if line.strip())
                total_records += records
                print(f"      - {f.name}: {records} records")
        
        if len(jsonl_files) > 3:
            print(f"      - ... and {len(jsonl_files) - 3} more files")
        
        print(f"\n   📊 Ready to upload ~{total_records}+ records to your API")
    else:
        print("   ⚠️  No JSONL files found. Run crawler first:")
        print("      ercot-crawler --out ./data --current")
else:
    print("   ⚠️  No data directory found. Run crawler first:")
    print("      ercot-crawler --out ./data --current")

print(f"\n🎯 Next Steps:")
print(f"   1. Set up your API server to handle the endpoints above")
print(f"   2. Test with: ercot-crawler --out ./data --current --upload-url YOUR_URL --api-key YOUR_KEY")
print(f"   3. Check server logs to verify data is being received")
print(f"   4. Set up scheduled runs with cron for regular updates")
