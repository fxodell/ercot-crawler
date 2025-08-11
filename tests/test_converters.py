"""Tests for document converters."""

import pytest
from pathlib import Path

from ercot_crawler.converters import (
    PDFConverter, OfficeConverter, TextConverter, GenericConverter
)


class TestPDFConverter:
    """Test cases for PDF converter."""
    
    def test_can_convert_pdf(self):
        """Test PDF file detection."""
        converter = PDFConverter()
        
        assert converter.can_convert(Path("test.pdf"))
        assert converter.can_convert(Path("TEST.PDF"))
        assert not converter.can_convert(Path("test.docx"))
        assert not converter.can_convert(Path("test.txt"))
    
    def test_mime_type(self):
        """Test MIME type detection."""
        converter = PDFConverter()
        assert converter.get_mime_type() == "application/pdf"
    
    def test_ocr_initialization(self):
        """Test OCR-enabled initialization."""
        converter_no_ocr = PDFConverter(enable_ocr=False)
        converter_with_ocr = PDFConverter(enable_ocr=True)
        
        assert converter_no_ocr.enable_ocr == False
        assert converter_with_ocr.enable_ocr == True


class TestOfficeConverter:
    """Test cases for Office document converter."""
    
    def test_can_convert_office_docs(self):
        """Test Office document detection."""
        converter = OfficeConverter()
        
        assert converter.can_convert(Path("test.docx"))
        assert converter.can_convert(Path("test.doc"))
        assert converter.can_convert(Path("TEST.DOCX"))
        assert not converter.can_convert(Path("test.pdf"))
        assert not converter.can_convert(Path("test.txt"))
    
    def test_mime_type(self):
        """Test MIME type for Office documents."""
        converter = OfficeConverter()
        assert converter.get_mime_type() == "application/vnd.ms-word"
    
    def test_convert_doc_fallback(self, temp_dir):
        """Test DOC file handling fallback."""
        converter = OfficeConverter()
        
        # Create a mock DOC file
        doc_path = temp_dir / "test.doc"
        doc_path.write_text("mock doc content")
        
        result = converter.convert_to_text(doc_path)
        
        # Should contain warning about legacy format
        assert "Legacy .doc file" in result
        assert doc_path.name in result


class TestTextConverter:
    """Test cases for text converter."""
    
    def test_can_convert_text(self):
        """Test text file detection."""
        converter = TextConverter()
        
        assert converter.can_convert(Path("test.txt"))
        assert converter.can_convert(Path("TEST.TXT"))
        assert not converter.can_convert(Path("test.pdf"))
        assert not converter.can_convert(Path("test.docx"))
    
    def test_mime_type(self):
        """Test MIME type for text files."""
        converter = TextConverter()
        assert converter.get_mime_type() == "text/plain"
    
    def test_convert_text_file(self, temp_dir):
        """Test text file conversion."""
        converter = TextConverter()
        
        # Create a test text file
        text_path = temp_dir / "test.txt"
        test_content = "This is a test text file.\nWith multiple lines."
        text_path.write_text(test_content, encoding="utf-8")
        
        result = converter.convert_to_text(text_path)
        assert result == test_content


class TestGenericConverter:
    """Test cases for generic/fallback converter."""
    
    def test_can_convert_anything(self):
        """Test that generic converter accepts any file."""
        converter = GenericConverter()
        
        assert converter.can_convert(Path("unknown.xyz"))
        assert converter.can_convert(Path("test.binary"))
        assert converter.can_convert(Path("no_extension"))
    
    def test_mime_type(self):
        """Test generic MIME type."""
        converter = GenericConverter()
        assert converter.get_mime_type() == "application/octet-stream"
    
    def test_convert_text_like_file(self, temp_dir):
        """Test conversion of text-like unknown file."""
        converter = GenericConverter()
        
        # Create a file with unknown extension but text content
        unknown_path = temp_dir / "test.unknown"
        test_content = "This is readable text content."
        unknown_path.write_text(test_content, encoding="utf-8")
        
        result = converter.convert_to_text(unknown_path)
        assert result == test_content
    
    def test_convert_binary_file(self, temp_dir):
        """Test conversion of binary file."""
        converter = GenericConverter()
        
        # Create a binary file
        binary_path = temp_dir / "test.bin"
        binary_path.write_bytes(b'\x00\x01\x02\x03\xff')
        
        result = converter.convert_to_text(binary_path)
        
        # Should indicate it's a binary file
        assert "Binary file type not supported" in result or "Error reading file" in result


class TestConverterUtilities:
    """Test cases for converter utility functions."""
    
    def test_chunk_content(self):
        """Test content chunking functionality."""
        from ercot_crawler.converters.base import BaseConverter
        
        # Create a concrete implementation for testing
        class TestConverter(BaseConverter):
            def can_convert(self, file_path): return True
            def convert_to_text(self, file_path): return ""
            def get_mime_type(self): return "test/test"
        
        converter = TestConverter()
        
        # Test chunking
        long_text = "A" * 100  # 100 characters
        chunks = converter.chunk_content(long_text, max_chars=30, overlap=5)
        
        assert len(chunks) > 1
        assert len(chunks[0]) <= 30
        
        # Test overlap
        if len(chunks) > 1:
            # Last 5 chars of first chunk should appear in second chunk
            overlap_text = chunks[0][-5:]
            assert chunks[1].startswith(overlap_text)
