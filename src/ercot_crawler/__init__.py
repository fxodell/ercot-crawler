"""ERCOT Crawler - A robust scraper for ERCOT Nodal Operating Guides."""

__version__ = "1.0.0"
__author__ = "Mike ODell"
__email__ = "mike@nfmconsulting.com"
__license__ = "MIT"

from .core.scraper import ERCOTScraper
from .config.settings import Config

__all__ = ["ERCOTScraper", "Config"]
