"""PDF document converter."""

import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import List

from .base import PageBasedConverter


class PDFConverter(PageBasedConverter):
    """Converter for PDF documents."""
    
    def __init__(self, enable_ocr: bool = False):
        self.enable_ocr = enable_ocr
    
    def can_convert(self, file_path: Path) -> bool:
        """Check if file is a PDF."""
        return file_path.suffix.lower() == ".pdf"
    
    def get_mime_type(self) -> str:
        """Get PDF MIME type."""
        return "application/pdf"
    
    def convert_to_pages(self, file_path: Path) -> List[str]:
        """Convert PDF to list of page texts."""
        try:
            import pdfplumber
        except ImportError:
            raise ImportError("pdfplumber is required for PDF processing. Install with: pip install pdfplumber")
        
        pdf_bytes = file_path.read_bytes()
        
        # Apply OCR if enabled and available
        if self.enable_ocr:
            pdf_bytes = self._apply_ocr_if_needed(pdf_bytes)
        
        # Extract text using pdfplumber
        return self._extract_text_with_pdfplumber(pdf_bytes)
    
    def _apply_ocr_if_needed(self, pdf_bytes: bytes) -> bytes:
        """Apply OCR to PDF if OCR is enabled."""
        try:
            # Create temporary files
            temp_dir = Path(tempfile.mkdtemp())
            input_path = temp_dir / f"input_{uuid.uuid4().hex}.pdf"
            output_path = temp_dir / f"output_{uuid.uuid4().hex}.pdf"
            
            # Write input PDF
            input_path.write_bytes(pdf_bytes)
            
            # Run ocrmypdf
            subprocess.run(
                ["ocrmypdf", "--force-ocr", str(input_path), str(output_path)],
                check=True,
                capture_output=True
            )
            
            # Read OCR'd PDF
            if output_path.exists():
                return output_path.read_bytes()
            
        except (subprocess.CalledProcessError, FileNotFoundError):
            # OCR failed or ocrmypdf not available, return original
            pass
        
        return pdf_bytes
    
    def _extract_text_with_pdfplumber(self, pdf_bytes: bytes) -> List[str]:
        """Extract text from PDF using pdfplumber."""
        import pdfplumber
        
        # Write to temporary file for pdfplumber
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(pdf_bytes)
            temp_path = Path(temp_file.name)
        
        try:
            pages = []
            with pdfplumber.open(str(temp_path)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    pages.append(text)
            return pages
        finally:
            # Clean up temporary file
            temp_path.unlink(missing_ok=True)
