# 🔍 ERCOT Nodal Operating Guides Crawler

> A robust Python application for crawling, processing, and converting ERCOT (Electric Reliability Council of Texas) Nodal Operating Guides into RAG-ready format.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## ✨ Features

- 🌐 **Multi-source Crawling**: Current guides + yearly library archives (2023-2024)
- 📄 **Multi-format Processing**: PDF, DOCX, DOC, TXT, ZIP files with intelligent extraction
- 🤖 **RAG-Ready Output**: JSONL format optimized for AI/ML pipelines and vector databases
- �� **Upload Integration**: Built-in API client with authentication and batch upload
- 🔄 **Retry Logic**: Robust error handling, exponential backoff, and network resilience
- 🛡️ **Respectful Crawling**: Robots.txt compliance, rate limiting, and polite delays
- 📊 **Progress Tracking**: Real-time progress bars and comprehensive logging
- 🔧 **Configurable**: CLI args, environment variables, and programmatic configuration

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Optional: LibreOffice (for legacy .doc file conversion)

```bash
# Install LibreOffice for better .doc support (optional)
brew install --cask libreoffice  # macOS
# sudo apt-get install libreoffice  # Ubuntu/Debian
