"""Test configuration and fixtures."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock

from ercot_crawler.config.settings import Config


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_config(temp_dir):
    """Create a test configuration."""
    config = Config()
    config.output_dir = temp_dir
    config.crawl_current = True
    config.library_years = ["2024"]
    config.delay = 0.1  # Speed up tests
    config.timeout = 5
    config.retries = 1
    return config


@pytest.fixture
def mock_session():
    """Create a mock requests session."""
    session = Mock()
    session.get.return_value.text = "<html><body>Test</body></html>"
    session.get.return_value.status_code = 200
    return session


@pytest.fixture
def sample_pdf_path(temp_dir):
    """Create a sample PDF file for testing."""
    pdf_path = temp_dir / "sample.pdf"
    # Create a minimal PDF-like file for testing
    pdf_path.write_text("Sample PDF content")
    return pdf_path


@pytest.fixture
def sample_html():
    """Sample HTML content for testing scrapers."""
    return """
    <html>
    <body>
        <h1>ERCOT Documents</h1>
        <div>
            <a href="/docs/sample.pdf">Sample PDF Document</a>
            <p>Effective: January 1, 2024</p>
        </div>
        <div>
            <a href="/docs/guide.docx">Operating Guide</a>
            <p>Effective: February 15, 2024</p>
        </div>
    </body>
    </html>
    """
