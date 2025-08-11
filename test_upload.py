#!/usr/bin/env python3
"""
Test script for ERCOT Crawler upload functionality.

This script tests the enhanced upload features including:
- Server health checks
- Authentication methods
- Batch uploading
- Error handling
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any

from src.ercot_crawler.api_client import ERCOTAPIClient
from src.ercot_crawler.utils.network import check_server_health, build_session

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_test_data(output_dir: Path) -> None:
    """Create sample test data for upload testing."""
    # Create directory structure
    chunks_dir = output_dir / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    
    # Create sample JSONL files
    sample_records = [
        {
            "text": "This is a test document about ERCOT operations.",
            "metadata": {"source": "test-doc.pdf", "page": 1}
        },
        {
            "text": "Second page of the test document with more content.",
            "metadata": {"source": "test-doc.pdf", "page": 2}
        },
        {
            "text": "Testing system requirements and operational procedures.",
            "metadata": {"source": "test-doc.pdf", "page": 3}
        }
    ]
    
    # Write test JSONL file
    test_file = chunks_dir / "test-document.jsonl"
    with test_file.open('w', encoding='utf-8') as f:
        for record in sample_records:
            f.write(json.dumps(record) + "\n")
    
    # Create manifest CSV
    manifest_data = [
        "title,url,local_file,processed_file,jsonl_file,mime_type,effective_date,hash,record_count,processed_at",
        f"Test Document,https://example.com/test.pdf,{output_dir}/raw/test.pdf,{output_dir}/processed/test.md,{test_file},application/pdf,2024-01-01,abc123,{len(sample_records)},2024-08-10T12:00:00Z"
    ]
    
    manifest_file = output_dir / "manifest.csv"
    with manifest_file.open('w', encoding='utf-8') as f:
        f.write("\n".join(manifest_data))
    
    logger.info(f"Created test data in {output_dir}")
    logger.info(f"Test JSONL: {test_file} ({len(sample_records)} records)")
    logger.info(f"Manifest: {manifest_file}")


def test_server_health(api_url: str) -> bool:
    """Test server health check functionality."""
    logger.info(f"Testing server health for: {api_url}")
    
    session = build_session("ERCOT-Test-Client/1.0", 30)
    health_info = check_server_health(session, api_url)
    
    if health_info['status'] == 'healthy':
        logger.info(f"✅ Server is healthy!")
        logger.info(f"   Endpoint: {health_info['endpoint']}")
        logger.info(f"   Response time: {health_info['response_time']:.2f}s")
        return True
    else:
        logger.error(f"❌ Server health check failed: {health_info.get('error')}")
        return False


def test_upload_functionality(api_url: str, test_data_dir: Path, 
                            api_key: str = None, username: str = None, password: str = None) -> bool:
    """Test the upload functionality with sample data."""
    logger.info("Testing upload functionality...")
    
    try:
        # Create API client
        client = ERCOTAPIClient(
            api_base_url=api_url,
            api_key=api_key,
            username=username,
            password=password,
            delay=0.1  # Faster for testing
        )
        
        # Test server health
        if not client.check_server_health():
            logger.error("❌ Server health check failed")
            return False
        
        # Test upload
        results = client.upload_crawl_results(test_data_dir)
        
        if results['uploaded'] > 0:
            logger.info(f"✅ Upload test successful!")
            logger.info(f"   Uploaded: {results['uploaded']} files")
            logger.info(f"   Failed: {results['failed']} files")
            
            # Test summary upload
            summary = client.upload_summary(test_data_dir)
            if summary:
                logger.info(f"✅ Summary upload successful!")
                logger.info(f"   Total records: {summary['total_records']}")
            
            return True
        else:
            logger.error(f"❌ Upload failed: {results}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Upload test failed with exception: {e}")
        return False


def test_mock_server() -> str:
    """Start a simple mock server for testing (if possible)."""
    try:
        from http.server import HTTPServer, BaseHTTPRequestHandler
        from threading import Thread
        import json
        
        class MockHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path in ['/health', '/api/health']:
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'status': 'ok', 'message': 'Mock server running'}).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def do_POST(self):
                if '/api/v1/' in self.path:
                    content_length = int(self.headers.get('Content-Length', 0))
                    post_data = self.rfile.read(content_length)
                    
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    
                    response = {'status': 'success', 'message': 'Data received', 'bytes': len(post_data)}
                    self.wfile.write(json.dumps(response).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def log_message(self, format, *args):
                # Suppress server logs
                pass
        
        # Start server on available port
        for port in range(8000, 8010):
            try:
                server = HTTPServer(('localhost', port), MockHandler)
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                
                url = f"http://localhost:{port}"
                logger.info(f"✅ Mock server started at {url}")
                return url
            except OSError:
                continue
        
        logger.error("❌ Could not start mock server")
        return None
        
    except ImportError:
        logger.warning("Mock server not available (missing dependencies)")
        return None


def main():
    """Main test function."""
    print("🧪 ERCOT Crawler Upload Test Suite")
    print("=" * 50)
    
    # Create test data
    test_dir = Path("./test_upload_data")
    create_test_data(test_dir)
    
    # Test with mock server
    mock_url = test_mock_server()
    if mock_url:
        print(f"\n📡 Testing with mock server: {mock_url}")
        
        # Test health check
        if test_server_health(mock_url):
            # Test upload
            test_upload_functionality(mock_url, test_dir)
    
    # Test with real server (if provided)
    import os
    real_api_url = os.getenv('TEST_API_URL')
    if real_api_url:
        print(f"\n🌐 Testing with real server: {real_api_url}")
        
        api_key = os.getenv('TEST_API_KEY')
        username = os.getenv('TEST_USERNAME') 
        password = os.getenv('TEST_PASSWORD')
        
        if test_server_health(real_api_url):
            test_upload_functionality(real_api_url, test_dir, api_key, username, password)
    
    # Show usage examples
    print(f"\n📋 Usage Examples:")
    print(f"   # Basic upload with API key")
    print(f"   ercot-crawler --out ./data --current --upload-url https://api.example.com --api-key YOUR_KEY")
    print(f"   ")
    print(f"   # Upload with username/password")
    print(f"   ercot-crawler --out ./data --current --upload-url https://api.example.com --username user --password pass")
    print(f"   ")
    print(f"   # Custom batch settings")
    print(f"   ercot-crawler --out ./data --current --upload-url https://api.example.com --api-key KEY --upload-batch-size 50 --upload-delay 1.0")
    print(f"   ")
    print(f"   # Environment variables")
    print(f"   export ERCOT_API_URL=https://api.example.com")
    print(f"   export ERCOT_API_KEY=your_api_key")
    print(f"   ercot-crawler --out ./data --current --upload-url $ERCOT_API_URL --api-key $ERCOT_API_KEY")
    
    # Cleanup
    import shutil
    if test_dir.exists():
        shutil.rmtree(test_dir)
        logger.info(f"Cleaned up test data: {test_dir}")


if __name__ == "__main__":
    main()
