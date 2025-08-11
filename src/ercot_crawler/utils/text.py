"""Text processing utilities for ERCOT Crawler."""

import re
from typing import Optional

from dateutil import parser as dateparser


def guess_effective_date(text: str) -> Optional[str]:
    """Extract an 'Effective: Month Day, Year' date from text if present."""
    # Try explicit "Effective:" pattern first
    match = re.search(
        r"Effective:\s*([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})", 
        text, 
        re.IGNORECASE
    )
    
    # Fall back to general date pattern
    if not match:
        match = re.search(r"([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})", text)
    
    if match:
        try:
            parsed_date = dateparser.parse(match.group(1))
            if parsed_date:
                return parsed_date.date().isoformat()
        except Exception:
            pass
    
    return None


def clean_text(text: str) -> str:
    """Clean and normalize text content."""
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove excessive newlines
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    
    return text.strip()


def extract_title_from_text(text: str, max_length: int = 100) -> str:
    """Extract a reasonable title from the beginning of text."""
    # Take first line or first sentence
    lines = text.split('\n')
    first_line = lines[0].strip() if lines else ""
    
    # If first line is very short, try to get more context
    if len(first_line) < 20 and len(lines) > 1:
        first_line = f"{first_line} {lines[1].strip()}"
    
    # Truncate if too long
    if len(first_line) > max_length:
        first_line = first_line[:max_length].rsplit(' ', 1)[0] + "..."
    
    return first_line or "Untitled Document"
