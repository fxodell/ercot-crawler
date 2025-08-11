"""Configuration management for ERCOT Crawler."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Set


@dataclass
class Config:
    """Configuration settings for ERCOT Crawler."""
    
    # Output settings
    output_dir: Path = field(default_factory=lambda: Path("./data"))
    
    # Crawling targets
    crawl_current: bool = False
    library_years: list[str] = field(default_factory=list)
    
    # Processing settings
    max_chars: int = 4000
    overlap: int = 400
    enable_ocr: bool = False
    allowed_extensions: Set[str] = field(
        default_factory=lambda: {".pdf", ".doc", ".docx", ".txt", ".zip"}
    )
    
    # Network settings
    delay: float = 0.8
    timeout: int = 30
    retries: int = 4
    user_agent: str = "NFM-ERCOT-RAG-Scraper/1.0 (+staging.nfmconsulting.com)"
    obey_robots: bool = True
    
    # URLs
    current_url: str = "https://www.ercot.com/mktrules/guides/noperating/current"
    library_base_url: str = "https://www.ercot.com/mktrules/guides/noperating/library"
    
    @classmethod
    def from_env(cls) -> Config:
        """Create configuration from environment variables."""
        config = cls()
        
        # Override with environment variables if present
        if output_dir := os.getenv("ERCOT_OUTPUT_DIR"):
            config.output_dir = Path(output_dir)
            
        if max_chars := os.getenv("ERCOT_MAX_CHARS"):
            config.max_chars = int(max_chars)
            
        if overlap := os.getenv("ERCOT_OVERLAP"):
            config.overlap = int(overlap)
            
        if delay := os.getenv("ERCOT_DELAY"):
            config.delay = float(delay)
            
        if timeout := os.getenv("ERCOT_TIMEOUT"):
            config.timeout = int(timeout)
            
        if retries := os.getenv("ERCOT_RETRIES"):
            config.retries = int(retries)
            
        if user_agent := os.getenv("ERCOT_USER_AGENT"):
            config.user_agent = user_agent
            
        config.enable_ocr = os.getenv("ERCOT_ENABLE_OCR", "").lower() in ("true", "1", "yes")
        config.obey_robots = os.getenv("ERCOT_OBEY_ROBOTS", "true").lower() in ("true", "1", "yes")
        
        return config
    
    def get_library_url(self, year: str) -> str:
        """Get the library URL for a specific year."""
        return f"{self.library_base_url}/{year}"
    
    def ensure_output_dirs(self) -> dict[str, Path]:
        """Create and return output directory structure."""
        dirs = {
            "raw": self.output_dir / "raw",
            "processed": self.output_dir / "processed", 
            "chunks": self.output_dir / "chunks",
        }
        
        for dir_path in dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)
            
        return dirs
