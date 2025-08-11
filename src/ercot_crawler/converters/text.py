"""Text file converter."""

from pathlib import Path

from .base import BaseConverter


class TextConverter(BaseConverter):
    """Converter for plain text files."""
    
    def can_convert(self, file_path: Path) -> bool:
        """Check if file is a text file."""
        return file_path.suffix.lower() == ".txt"
    
    def get_mime_type(self) -> str:
        """Get text MIME type."""
        return "text/plain"
    
    def convert_to_text(self, file_path: Path) -> str:
        """Convert text file to string."""
        try:
            return file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ["latin-1", "cp1252", "iso-8859-1"]:
                try:
                    return file_path.read_text(encoding=encoding)
                except UnicodeDecodeError:
                    continue
            
            # If all else fails, read with error handling
            return file_path.read_text(encoding="utf-8", errors="ignore")


class GenericConverter(BaseConverter):
    """Fallback converter for unknown file types."""
    
    def can_convert(self, file_path: Path) -> bool:
        """This converter can attempt to handle any file."""
        return True
    
    def get_mime_type(self) -> str:
        """Get generic MIME type."""
        return "application/octet-stream"
    
    def convert_to_text(self, file_path: Path) -> str:
        """Attempt to convert unknown file to text."""
        extension = file_path.suffix.lower()
        
        # Try to read as text
        try:
            return file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return f"[Binary file type not supported: {extension}]"
        except Exception as e:
            return f"[Error reading file: {e}]"
