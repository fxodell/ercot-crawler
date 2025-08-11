"""Document processing functionality."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

from ..config.settings import Config
from ..converters import (
    PDFConverter, OfficeConverter, TextConverter, GenericConverter,
    PageBasedConverter
)
from ..utils.files import file_sha256, write_text_file


class DocumentProcessor:
    """Handles document conversion and chunking."""
    
    def __init__(self, config: Config):
        self.config = config
        self.converters = [
            PDFConverter(enable_ocr=config.enable_ocr),
            OfficeConverter(),
            TextConverter(),
            GenericConverter(),  # Fallback converter
        ]
    
    def process_document(
        self, 
        file_path: Path, 
        source_url: str, 
        title: str,
        effective_date: str | None,
        output_dirs: Dict[str, Path]
    ) -> Dict[str, any]:
        """Process a single document and generate outputs."""
        
        # Find appropriate converter
        converter = self._get_converter(file_path)
        
        # Generate output file names
        base_name = file_path.stem
        md_path = output_dirs["processed"] / f"{base_name}.md"
        jsonl_path = output_dirs["chunks"] / f"{base_name}.jsonl"
        
        # Convert document
        if isinstance(converter, PageBasedConverter):
            # Page-based processing (e.g., PDFs)
            pages = converter.convert_to_pages(file_path)
            full_text = "\n\n".join(pages)
            records = self._create_page_records(pages, source_url)
        else:
            # Text-based processing with chunking
            full_text = converter.convert_to_text(file_path)
            chunks = converter.chunk_content(
                full_text, 
                self.config.max_chars, 
                self.config.overlap
            )
            records = self._create_chunk_records(chunks, source_url)
        
        # Write markdown file
        write_text_file(md_path, full_text)
        
        # Write JSONL file
        self._write_jsonl_records(jsonl_path, records)
        
        # Create metadata
        metadata = {
            "title": title,
            "url": source_url,
            "local_file": str(file_path),
            "processed_file": str(md_path),
            "jsonl_file": str(jsonl_path),
            "hash": file_sha256(file_path),
            "effective_date": effective_date,
            "mime_type": converter.get_mime_type(),
            "record_count": len(records),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        
        return metadata
    
    def _get_converter(self, file_path: Path):
        """Find the appropriate converter for a file."""
        for converter in self.converters:
            if converter.can_convert(file_path):
                return converter
        
        # Should never reach here due to GenericConverter fallback
        raise ValueError(f"No converter found for {file_path}")
    
    def _create_page_records(self, pages: List[str], source_url: str) -> List[Dict]:
        """Create JSONL records for page-based content."""
        from urllib.parse import urlparse
        source_name = Path(urlparse(source_url).path).name
        
        records = []
        for page_num, page_text in enumerate(pages, start=1):
            record = {
                "text": page_text,
                "metadata": {
                    "source": source_name,
                    "page": page_num
                }
            }
            records.append(record)
        
        return records
    
    def _create_chunk_records(self, chunks: List[str], source_url: str) -> List[Dict]:
        """Create JSONL records for chunked content."""
        from urllib.parse import urlparse
        source_name = Path(urlparse(source_url).path).name
        
        records = []
        for chunk_num, chunk_text in enumerate(chunks, start=1):
            record = {
                "text": chunk_text,
                "metadata": {
                    "source": source_name,
                    "page": chunk_num  # Using 'page' for consistency with schema
                }
            }
            records.append(record)
        
        return records
    
    def _write_jsonl_records(self, output_path: Path, records: List[Dict]) -> None:
        """Write records to JSONL file."""
        with output_path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
