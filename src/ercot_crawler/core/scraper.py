"""Main ERCOT scraper implementation."""

import csv
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from ..config.settings import Config
from ..utils.files import is_asset_link
from ..utils.network import (
    build_session, load_robots_txt, is_allowed_by_robots, 
    polite_request, create_retry_decorator
)
from ..utils.text import guess_effective_date
from .downloader import FileDownloader
from .processor import DocumentProcessor


class ERCOTScraper:
    """Main scraper for ERCOT Nodal Operating Guides."""
    
    def __init__(self, config: Config):
        self.config = config
        self.session = build_session(config.user_agent, config.timeout)
        self.downloader = FileDownloader(config)
        self.processor = DocumentProcessor(config)
        self.robots_parser = None
        self.logger = self._setup_logging()
        
        # Setup retry decorator
        self.retry_request = create_retry_decorator(config.retries)
        
        # Load robots.txt if required
        if config.obey_robots:
            self.robots_parser = load_robots_txt(config.current_url)
    
    def scrape(self) -> None:
        """Run the complete scraping process."""
        self.logger.info("Starting ERCOT scraping process")
        
        # Setup output directories
        output_dirs = self.config.ensure_output_dirs()
        
        # Collect all assets to download
        assets = self._collect_all_assets()
        self.logger.info(f"Found {len(assets)} unique assets to process")
        
        # Process each asset
        manifest_data = []
        for url, title, effective_date in assets:
            try:
                metadata = self._process_single_asset(
                    url, title, effective_date, output_dirs
                )
                manifest_data.append(metadata)
            except Exception as e:
                self.logger.warning(f"Failed to process {url}: {e}")
        
        # Write manifest
        self._write_manifest(self.config.output_dir, manifest_data)
        
        self.logger.info(f"Scraping complete. Output saved to: {self.config.output_dir}")
    
    def _collect_all_assets(self) -> List[Tuple[str, str, Optional[str]]]:
        """Collect assets from all configured sources."""
        all_assets = []
        
        # Scrape current guides
        if self.config.crawl_current:
            if self._is_url_allowed(self.config.current_url):
                current_assets = self._extract_assets_from_current()
                all_assets.extend(current_assets)
            else:
                self.logger.warning("Current page blocked by robots.txt")
        
        # Scrape library years
        for year in self.config.library_years:
            year_url = self.config.get_library_url(year)
            if self._is_url_allowed(year_url):
                try:
                    year_assets = self._extract_assets_from_library_year(year_url)
                    all_assets.extend(year_assets)
                except Exception as e:
                    self.logger.warning(f"Failed to process library year {year}: {e}")
            else:
                self.logger.warning(f"Library year {year} blocked by robots.txt")
        
        # Deduplicate by URL
        seen_urls = set()
        unique_assets = []
        for url, title, effective_date in all_assets:
            if url not in seen_urls:
                seen_urls.add(url)
                unique_assets.append((url, title, effective_date))
        
        return unique_assets
    
    def _extract_assets_from_current(self) -> List[Tuple[str, str, Optional[str]]]:
        """Extract assets from the current guides page."""
        self.logger.info("Extracting assets from current guides page")
        
        soup = self._get_soup_from_url(self.config.current_url)
        assets = []
        
        for link in soup.find_all("a", href=True):
            href = urljoin(self.config.current_url, link["href"])
            
            if is_asset_link(href, self.config.allowed_extensions):
                # Extract title and effective date
                title = link.get_text(strip=True) or Path(href).name
                
                # Look for effective date in parent context
                parent_text = ""
                if link.parent:
                    parent_text = link.parent.get_text(" ", strip=True)
                
                effective_date = guess_effective_date(parent_text)
                if not effective_date:
                    # Fallback to page-wide search
                    page_text = soup.get_text(" ", strip=True)
                    effective_date = guess_effective_date(page_text)
                
                assets.append((href, title, effective_date))
        
        self.logger.info(f"Found {len(assets)} assets on current page")
        return assets
    
    def _extract_assets_from_library_year(self, year_url: str) -> List[Tuple[str, str, Optional[str]]]:
        """Extract assets from a library year page."""
        self.logger.info(f"Extracting assets from library year: {year_url}")
        
        try:
            soup = self._get_soup_from_url(year_url)
            assets = []
            
            for link in soup.find_all("a", href=True):
                href = urljoin(year_url, link["href"])
                
                if is_asset_link(href, self.config.allowed_extensions):
                    title = link.get_text(strip=True) or Path(href).name
                    
                    # Look for effective date in surrounding context
                    effective_date = None
                    if link.find_parent():
                        block_text = link.find_parent().get_text(" ", strip=True)
                        effective_date = guess_effective_date(block_text)
                    
                    assets.append((href, title, effective_date))
            
            self.logger.info(f"Found {len(assets)} assets on library year page")
            return assets
            
        except Exception as e:
            if "404" in str(e) or "Not Found" in str(e):
                year = year_url.split('/')[-1]
                self.logger.warning(f"Library year {year} not available yet (404 error)")
            else:
                self.logger.warning(f"Failed to access library year {year_url}: {e}")
            return []
    
    def _process_single_asset(
        self, 
        url: str, 
        title: str, 
        effective_date: Optional[str],
        output_dirs: dict
    ) -> dict:
        """Download and process a single asset."""
        if not self._is_url_allowed(url):
            raise ValueError(f"URL blocked by robots.txt: {url}")
        
        # Download file
        file_path = self.downloader.download_file(
            self.session, url, output_dirs["raw"]
        )
        
        # Handle ZIP extraction
        files_to_process = [file_path]
        if file_path.suffix.lower() == ".zip":
            extracted_files = self.downloader.extract_zip_contents(
                file_path, output_dirs["raw"]
            )
            if extracted_files:
                files_to_process = [
                    f for f in extracted_files 
                    if f.suffix.lower() in self.config.allowed_extensions
                ]
        
        # Process each file
        all_metadata = []
        for file_to_process in files_to_process:
            if file_to_process.suffix.lower() in self.config.allowed_extensions:
                metadata = self.processor.process_document(
                    file_to_process, url, title, effective_date, output_dirs
                )
                all_metadata.append(metadata)
        
        # Return metadata for first/main file
        return all_metadata[0] if all_metadata else {}
    
    def _get_soup_from_url(self, url: str) -> BeautifulSoup:
        """Get BeautifulSoup object from URL with retry logic."""
        response = self._polite_request_with_retry(url)
        return BeautifulSoup(response.text, "lxml")
    
    @property
    def _polite_request_with_retry(self):
        """Create retry-wrapped request method."""
        @self.retry_request
        def _request(url: str) -> requests.Response:
            return polite_request(self.session, url, self.config.delay)
        return _request
    
    def _is_url_allowed(self, url: str) -> bool:
        """Check if URL is allowed by robots.txt."""
        if not self.config.obey_robots or not self.robots_parser:
            return True
        return is_allowed_by_robots(self.robots_parser, url, self.config.user_agent)
    
    def _write_manifest(self, output_dir: Path, manifest_data: List[dict]) -> None:
        """Write processing manifest to CSV."""
        manifest_path = output_dir / "manifest.csv"
        
        if not manifest_data:
            return
        
        fieldnames = [
            "title", "url", "local_file", "processed_file", "jsonl_file",
            "mime_type", "effective_date", "hash", "record_count", "processed_at"
        ]
        
        with manifest_path.open("w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(manifest_data)
        
        self.logger.info(f"Manifest written to: {manifest_path}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the scraper."""
        logger = logging.getLogger("ercot_scraper")
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "[%(levelname)s] %(name)s: %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        
        return logger
