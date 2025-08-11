"""Base converter interface."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Tuple


class BaseConverter(ABC):
    """Abstract base class for document converters."""
    
    @abstractmethod
    def can_convert(self, file_path: Path) -> bool:
        """Check if this converter can handle the given file."""
        pass
    
    @abstractmethod
    def convert_to_text(self, file_path: Path) -> str:
        """Convert file to plain text."""
        pass
    
    @abstractmethod
    def get_mime_type(self) -> str:
        """Get the MIME type this converter handles."""
        pass
    
    def chunk_content(self, content: str, max_chars: int, overlap: int) -> List[str]:
        """Split content into chunks. Default implementation."""
        from ..utils.files import chunk_text
        return chunk_text(content, max_chars, overlap)


class PageBasedConverter(BaseConverter):
    """Base class for converters that process content page by page."""
    
    @abstractmethod
    def convert_to_pages(self, file_path: Path) -> List[str]:
        """Convert file to a list of page texts."""
        pass
    
    def convert_to_text(self, file_path: Path) -> str:
        """Convert file to plain text by joining all pages."""
        pages = self.convert_to_pages(file_path)
        return "\n\n".join(pages)
