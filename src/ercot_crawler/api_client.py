"""API client for uploading ERCOT crawler results to a server."""

import json
import requests
from pathlib import Path
from typing import Dict, List, Optional
import logging

from .utils.network import (
    build_session, polite_post, batch_upload_jsonl_records, 
    check_server_health, authenticate_session, create_retry_decorator
)

logger = logging.getLogger(__name__)


class ERCOTAPIClient:
    """Client for uploading crawler results to an API server."""
    
    def __init__(self, api_base_url: str, api_key: Optional[str] = None, 
                 username: Optional[str] = None, password: Optional[str] = None,
                 delay: float = 0.5, retries: int = 3):
        self.api_base_url = api_base_url.rstrip('/')
        self.api_key = api_key
        self.delay = delay
        self.session = build_session(
            user_agent="ERCOT-Crawler-Client/1.0",
            timeout=120
        )
        
        # Setup retry decorator
        self.retry_upload = create_retry_decorator(retries)
        
        # Setup authentication
        if api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            })
        elif username and password:
            self._authenticate_with_credentials(username, password)
    
    def _authenticate_with_credentials(self, username: str, password: str) -> bool:
        """Authenticate using username/password."""
        auth_endpoints = [
            f'{self.api_base_url}/auth/login',
            f'{self.api_base_url}/api/auth/login',
            f'{self.api_base_url}/login'
        ]
        
        credentials = {'username': username, 'password': password}
        
        for endpoint in auth_endpoints:
            if authenticate_session(self.session, endpoint, credentials):
                logger.info(f"Successfully authenticated with {endpoint}")
                return True
        
        logger.warning("Authentication failed with all endpoints")
        return False
    
    def upload_jsonl_file(self, jsonl_path: Path, metadata: Dict) -> bool:
        """Upload a JSONL file to the server."""
        return self._upload_jsonl_with_retry(jsonl_path, metadata)
    
    @property
    def _upload_jsonl_with_retry(self):
        """Create retry-wrapped upload method."""
        @self.retry_upload
        def _upload(jsonl_path: Path, metadata: Dict) -> bool:
            return self._upload_jsonl_impl(jsonl_path, metadata)
        return _upload
    
    def _upload_jsonl_impl(self, jsonl_path: Path, metadata: Dict) -> bool:
        """Implementation of JSONL file upload."""
        try:
            # Read JSONL records
            records = []
            with jsonl_path.open('r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    if line.strip():
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError as e:
                            logger.warning(f"Invalid JSON on line {line_num} in {jsonl_path}: {e}")
            
            if not records:
                logger.warning(f"No valid records found in {jsonl_path}")
                return False
            
            # Enhanced metadata
            enhanced_metadata = {
                **metadata,
                'source_file': jsonl_path.name,
                'record_count': len(records),
                'file_size': jsonl_path.stat().st_size,
                'upload_timestamp': None  # Will be set by server
            }
            
            # Determine upload method based on record count
            if len(records) <= 50:
                # Small file - upload in one request
                return self._upload_single_batch(records, enhanced_metadata)
            else:
                # Large file - upload in batches
                return self._upload_multiple_batches(records, enhanced_metadata)
            
        except Exception as e:
            logger.error(f"Failed to upload {jsonl_path}: {e}")
            return False
    
    def _upload_single_batch(self, records: List[Dict], metadata: Dict) -> bool:
        """Upload records in a single batch."""
        payload = {
            'metadata': metadata,
            'records': records
        }
        
        try:
            response = polite_post(
                self.session, 
                f'{self.api_base_url}/api/v1/documents',
                payload, 
                self.delay
            )
            logger.info(f"Successfully uploaded {len(records)} records in single batch")
            return True
            
        except Exception as e:
            logger.error(f"Single batch upload failed: {e}")
            return False
    
    def _upload_multiple_batches(self, records: List[Dict], metadata: Dict) -> bool:
        """Upload records in multiple batches."""
        try:
            responses = batch_upload_jsonl_records(
                self.session,
                f'{self.api_base_url}/api/v1/documents/batch',
                records,
                metadata,
                self.delay,
                batch_size=100
            )
            
            success_count = sum(1 for r in responses if r.status_code < 400)
            logger.info(f"Batch upload completed: {success_count}/{len(responses)} batches successful")
            
            return success_count == len(responses)
            
        except Exception as e:
            logger.error(f"Batch upload failed: {e}")
            return False
    
    def upload_crawl_results(self, output_dir: Path) -> Dict[str, int]:
        """Upload all results from a crawl session."""
        chunks_dir = output_dir / 'chunks'
        manifest_path = output_dir / 'manifest.csv'
        
        results = {'uploaded': 0, 'failed': 0, 'skipped': 0}
        
        if not chunks_dir.exists():
            logger.warning(f"No chunks directory found at {chunks_dir}")
            return results
        
        # Read manifest for metadata
        manifest_data = self._load_manifest(manifest_path)
        
        # Upload each JSONL file
        jsonl_files = list(chunks_dir.glob('*.jsonl'))
        logger.info(f"Found {len(jsonl_files)} JSONL files to upload")
        
        for i, jsonl_file in enumerate(jsonl_files, 1):
            logger.info(f"Processing file {i}/{len(jsonl_files)}: {jsonl_file.name}")
            
            metadata = manifest_data.get(jsonl_file.name, {
                'title': jsonl_file.stem,
                'source_file': jsonl_file.name
            })
            
            if self.upload_jsonl_file(jsonl_file, metadata):
                results['uploaded'] += 1
            else:
                results['failed'] += 1
        
        return results
    
    def _load_manifest(self, manifest_path: Path) -> Dict[str, Dict]:
        """Load manifest data for metadata lookup."""
        manifest_data = {}
        
        if not manifest_path.exists():
            logger.warning(f"No manifest file found at {manifest_path}")
            return manifest_data
        
        try:
            import csv
            with manifest_path.open('r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'jsonl_file' in row:
                        filename = Path(row['jsonl_file']).name
                        manifest_data[filename] = row
                    elif 'processed_file' in row:
                        # Fallback: derive JSONL filename from processed file
                        processed_path = Path(row['processed_file'])
                        jsonl_filename = f"{processed_path.stem}.jsonl"
                        manifest_data[jsonl_filename] = row
                        
        except Exception as e:
            logger.warning(f"Failed to load manifest: {e}")
        
        return manifest_data
    
    def check_server_health(self) -> bool:
        """Check if the server is accessible."""
        health_info = check_server_health(self.session, self.api_base_url)
        
        if health_info['status'] == 'healthy':
            logger.info(f"Server is healthy (response time: {health_info['response_time']:.2f}s)")
            return True
        else:
            logger.error(f"Server health check failed: {health_info.get('error', 'Unknown error')}")
            return False
    
    def upload_summary(self, output_dir: Path) -> Dict:
        """Generate and upload a summary of the crawl session."""
        try:
            chunks_dir = output_dir / 'chunks'
            manifest_path = output_dir / 'manifest.csv'
            
            # Calculate summary statistics
            jsonl_files = list(chunks_dir.glob('*.jsonl')) if chunks_dir.exists() else []
            total_records = 0
            total_size = 0
            
            for jsonl_file in jsonl_files:
                with jsonl_file.open('r') as f:
                    total_records += sum(1 for line in f if line.strip())
                total_size += jsonl_file.stat().st_size
            
            summary = {
                'crawl_timestamp': output_dir.stat().st_mtime,
                'total_files': len(jsonl_files),
                'total_records': total_records,
                'total_size_bytes': total_size,
                'output_directory': str(output_dir),
                'manifest_exists': manifest_path.exists()
            }
            
            # Upload summary
            response = polite_post(
                self.session,
                f'{self.api_base_url}/api/v1/crawl-summary',
                summary,
                self.delay
            )
            
            logger.info("Crawl summary uploaded successfully")
            return summary
            
        except Exception as e:
            logger.error(f"Failed to upload crawl summary: {e}")
            return {}


def upload_to_server(output_dir: Path, api_url: str, api_key: Optional[str] = None,
                    username: Optional[str] = None, password: Optional[str] = None) -> None:
    """Convenience function to upload crawl results to server."""
    client = ERCOTAPIClient(api_url, api_key, username, password)
    
    # Check server health
    if not client.check_server_health():
        logger.error(f"Server at {api_url} is not accessible")
        return
    
    # Upload results
    logger.info("Starting upload of crawl results...")
    results = client.upload_crawl_results(output_dir)
    
    # Upload summary
    summary = client.upload_summary(output_dir)
    
    logger.info(f"Upload complete: {results['uploaded']} successful, {results['failed']} failed")
    if summary:
        logger.info(f"Summary: {summary['total_records']} records from {summary['total_files']} files")


# Example usage in main crawler
def main_with_upload():
    """Example of running crawler and uploading results."""
    from ercot_crawler import ERCOTScraper, Config
    import os
    
    # Run crawler
    config = Config()
    config.output_dir = Path("./data")
    config.crawl_current = True
    
    scraper = ERCOTScraper(config)
    scraper.scrape()
    
    # Upload results if API is configured
    api_url = os.getenv('ERCOT_API_URL')
    api_key = os.getenv('ERCOT_API_KEY') 
    username = os.getenv('ERCOT_USERNAME')
    password = os.getenv('ERCOT_PASSWORD')
    
    if api_url:
        logger.info("Uploading results to server...")
        upload_to_server(config.output_dir, api_url, api_key, username, password)
    else:
        logger.info("No API URL configured, skipping upload")


if __name__ == "__main__":
    main_with_upload()
