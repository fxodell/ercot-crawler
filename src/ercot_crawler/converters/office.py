"""Microsoft Office document converter."""

from pathlib import Path

from .base import BaseConverter


class OfficeConverter(BaseConverter):
    """Converter for Microsoft Office documents (DOC, DOCX)."""
    
    def can_convert(self, file_path: Path) -> bool:
        """Check if file is a supported Office document."""
        return file_path.suffix.lower() in {".doc", ".docx"}
    
    def get_mime_type(self) -> str:
        """Get Office document MIME type."""
        return "application/vnd.ms-word"
    
    def convert_to_text(self, file_path: Path) -> str:
        """Convert Office document to text."""
        extension = file_path.suffix.lower()
        
        if extension == ".docx":
            return self._convert_docx(file_path)
        elif extension == ".doc":
            return self._convert_doc(file_path)
        else:
            raise ValueError(f"Unsupported file type: {extension}")
    
    def _convert_docx(self, file_path: Path) -> str:
        """Convert DOCX to Markdown using mammoth."""
        try:
            import mammoth
        except ImportError:
            raise ImportError("mammoth is required for DOCX processing. Install with: pip install mammoth")
        
        try:
            with file_path.open("rb") as docx_file:
                result = mammoth.convert_to_markdown(docx_file)
                return result.value
        except Exception as e:
            return f"[Error converting DOCX: {e}]"
    
    def _convert_doc(self, file_path: Path) -> str:
        """Handle legacy DOC files with LibreOffice conversion."""
        import subprocess
        import tempfile
        import shutil
        
        # Check if LibreOffice is available
        try:
            subprocess.run(['libreoffice', '--version'], 
                         capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return (
                f"[Legacy .doc file detected: {file_path.name}]\n"
                f"LibreOffice not found. For better text extraction:\n"
                f"1. Install LibreOffice: brew install --cask libreoffice\n"
                f"2. Or manually convert to .docx format\n"
                f"3. Re-run the crawler"
            )
        
        # Convert DOC to DOCX using LibreOffice
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            try:
                # Copy DOC file to temp directory
                temp_doc = temp_path / file_path.name
                shutil.copy2(file_path, temp_doc)
                
                # Convert to DOCX
                subprocess.run([
                    'libreoffice', '--headless', '--convert-to', 'docx',
                    '--outdir', str(temp_path), str(temp_doc)
                ], check=True, capture_output=True)
                
                # Find the converted DOCX file
                docx_file = temp_path / f"{file_path.stem}.docx"
                if docx_file.exists():
                    return self._convert_docx(docx_file)
                else:
                    return f"[Failed to convert {file_path.name}: DOCX output not found]"
                    
            except subprocess.CalledProcessError as e:
                return (
                    f"[Error converting {file_path.name} with LibreOffice]\n"
                    f"Error: {e}\n"
                    f"Consider manually converting to .docx format"
                )
            except Exception as e:
                return f"[Unexpected error converting {file_path.name}: {e}]"
