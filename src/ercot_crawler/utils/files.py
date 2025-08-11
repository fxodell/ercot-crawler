"""File utilities for ERCOT Crawler."""

import hashlib
import re
from pathlib import Path
from typing import List
from urllib.parse import urlparse


def safe_filename(name: str) -> str:
    """Sanitize a filename for safe filesystem storage."""
    name = re.sub(r"[^\w.\-+]+", "_", name, flags=re.UNICODE).strip("_")
    return name or "file"


def file_sha256(path: Path) -> str:
    """Calculate SHA-256 hash of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def get_extension_from_url(url: str) -> str:
    """Extract file extension from URL."""
    return Path(urlparse(url).path).suffix.lower()


def is_asset_link(href: str | None, allowed_extensions: set[str]) -> bool:
    """Check if a link points to an allowed asset type."""
    if not href:
        return False
    return get_extension_from_url(href) in allowed_extensions


def write_text_file(path: Path, content: str) -> None:
    """Write text content to file with UTF-8 encoding."""
    path.write_text(content, encoding="utf-8")


def chunk_text(text: str, max_chars: int, overlap: int) -> List[str]:
    """Split text into overlapping chunks."""
    # Normalize line endings
    text = re.sub(r"\r\n?", "\n", text)
    
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = min(text_length, start + max_chars)
        chunk = text[start:end]
        chunks.append(chunk)
        
        if end == text_length:
            break
            
        # Move start position with overlap
        start = max(0, end - overlap)
    
    return chunks
