"""File download functionality."""

import zipfile
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse

import requests
from tqdm import tqdm

from ..config.settings import Config
from ..utils.files import safe_filename
from ..utils.network import create_retry_decorator


class FileDownloader:
    """Handles downloading and extracting files."""
    
    def __init__(self, config: Config):
        self.config = config
        self.retry_download = create_retry_decorator(config.retries)
    
    def download_file(self, session: requests.Session, url: str, dest_dir: Path) -> Path:
        """Download a file from URL to destination directory."""
        return self._download_with_retry(session, url, dest_dir)
    
    def extract_zip_contents(self, zip_path: Path, extract_dir: Path) -> List[Path]:
        """Extract ZIP file contents and return list of extracted files."""
        extracted_files = []
        
        if zip_path.suffix.lower() != ".zip":
            return extracted_files
        
        try:
            with zipfile.ZipFile(zip_path, "r") as zip_file:
                # Create extraction directory
                target_dir = extract_dir / zip_path.stem
                target_dir.mkdir(parents=True, exist_ok=True)
                
                # Extract all files
                zip_file.extractall(target_dir)
                
                # Collect extracted file paths
                for member in zip_file.namelist():
                    member_path = target_dir / member
                    if member_path.is_file():
                        extracted_files.append(member_path)
                        
        except zipfile.BadZipFile:
            print(f"Warning: Bad ZIP file: {zip_path}")
        except Exception as e:
            print(f"Warning: Failed to extract {zip_path}: {e}")
        
        return extracted_files
    
    @property
    def _download_with_retry(self):
        """Create retry-wrapped download method."""
        @self.retry_download
        def _download(session: requests.Session, url: str, dest_dir: Path) -> Path:
            return self._download_file_impl(session, url, dest_dir)
        return _download
    
    def _download_file_impl(self, session: requests.Session, url: str, dest_dir: Path) -> Path:
        """Implementation of file download."""
        # Ensure destination directory exists
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate safe filename
        filename = safe_filename(Path(urlparse(url).path).name or "download")
        output_path = dest_dir / filename
        
        # Skip if file already exists
        if output_path.exists():
            return output_path
        
        # Add politeness delay
        import time
        time.sleep(self.config.delay)
        
        # Download with progress bar
        with session.get(url, stream=True) as response:
            response.raise_for_status()
            
            # Get file size for progress bar
            total_size = int(response.headers.get("Content-Length", 0)) or None
            
            with open(output_path, "wb") as file, \
                 tqdm(total=total_size, unit="B", unit_scale=True, 
                      desc=filename, leave=False) as progress_bar:
                      
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        file.write(chunk)
                        if total_size:
                            progress_bar.update(len(chunk))
        
        return output_path
