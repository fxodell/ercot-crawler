"""Tests for the main scraper functionality."""

import pytest
from unittest.mock import Mock, patch
from bs4 import BeautifulSoup

from ercot_crawler.core.scraper import ERCOTScraper


class TestERCOTScraper:
    """Test cases for ERCOTScraper class."""
    
    def test_scraper_initialization(self, test_config):
        """Test that scraper initializes correctly."""
        scraper = ERCOTScraper(test_config)
        
        assert scraper.config == test_config
        assert scraper.session is not None
        assert scraper.downloader is not None
        assert scraper.processor is not None
        assert scraper.logger is not None
    
    @patch('ercot_crawler.core.scraper.BeautifulSoup')
    @patch('ercot_crawler.utils.network.polite_request')
    def test_extract_assets_from_current(self, mock_request, mock_soup, test_config, sample_html):
        """Test asset extraction from current page."""
        # Setup mocks
        mock_request.return_value.text = sample_html
        mock_soup.return_value = BeautifulSoup(sample_html, 'html.parser')
        
        scraper = ERCOTScraper(test_config)
        
        # Mock the retry decorator to avoid actual network calls
        with patch.object(scraper, '_polite_request_with_retry') as mock_retry:
            mock_retry.return_value.text = sample_html
            
            assets = scraper._extract_assets_from_current()
            
            # Should find PDF and DOCX assets
            assert len(assets) >= 1
            
            # Check that URLs are properly formed
            for url, title, effective_date in assets:
                assert url.startswith('http')
                assert title is not None
    
    def test_is_url_allowed_with_robots_disabled(self, test_config):
        """Test URL checking when robots.txt is disabled."""
        test_config.obey_robots = False
        scraper = ERCOTScraper(test_config)
        
        # Should allow any URL when robots.txt is disabled
        assert scraper._is_url_allowed("https://example.com/any-path")
    
    @patch('ercot_crawler.utils.network.load_robots_txt')
    def test_is_url_allowed_with_robots_enabled(self, mock_load_robots, test_config):
        """Test URL checking when robots.txt is enabled."""
        test_config.obey_robots = True
        
        # Mock robots parser
        mock_robots = Mock()
        mock_robots.can_fetch.return_value = True
        mock_load_robots.return_value = mock_robots
        
        scraper = ERCOTScraper(test_config)
        scraper.robots_parser = mock_robots
        
        # Should check robots.txt
        result = scraper._is_url_allowed("https://example.com/allowed-path")
        assert result == True
        
        mock_robots.can_fetch.assert_called_once()


class TestAssetExtraction:
    """Test cases for asset extraction logic."""
    
    def test_extract_assets_from_html(self, sample_html):
        """Test extraction of assets from HTML content."""
        soup = BeautifulSoup(sample_html, 'html.parser')
        
        # Find all links
        links = soup.find_all('a', href=True)
        assert len(links) >= 2
        
        # Check that we can identify asset links
        pdf_links = [link for link in links if link['href'].endswith('.pdf')]
        docx_links = [link for link in links if link['href'].endswith('.docx')]
        
        assert len(pdf_links) >= 1
        assert len(docx_links) >= 1
    
    def test_effective_date_extraction(self, sample_html):
        """Test extraction of effective dates from HTML."""
        from ercot_crawler.utils.text import guess_effective_date
        
        soup = BeautifulSoup(sample_html, 'html.parser')
        text = soup.get_text()
        
        # Should find at least one date
        date = guess_effective_date(text)
        assert date is not None
        assert "2024" in date
