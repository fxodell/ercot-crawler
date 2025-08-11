#!/bin/bash
# ERCOT Crawler Setup Script

set -e

echo "🚀 ERCOT Crawler Setup"
echo "====================="

# Check Python version
echo "📋 Checking Python version..."
python3 --version

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Install package in development mode
echo "🔧 Installing ERCOT Crawler in development mode..."
pip install -e .

# Optional: Install OCR support
read -p "🔍 Install OCR support (ocrmypdf + tesseract)? [y/N]: " install_ocr
if [[ $install_ocr =~ ^[Yy]$ ]]; then
    echo "🔍 Installing OCR dependencies..."
    
    # Check OS and install tesseract
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install tesseract
        else
            echo "⚠️ Homebrew not found. Please install tesseract manually:"
            echo "   brew install tesseract"
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v apt-get &> /dev/null; then
            sudo apt-get update
            sudo apt-get install tesseract-ocr
        elif command -v yum &> /dev/null; then
            sudo yum install tesseract
        else
            echo "⚠️ Please install tesseract manually for your Linux distribution"
        fi
    else
        echo "⚠️ Please install tesseract manually for your operating system"
    fi
    
    # Install ocrmypdf
    pip install ocrmypdf
fi

# Install development dependencies
read -p "🛠️ Install development dependencies (testing, linting, etc.)? [y/N]: " install_dev
if [[ $install_dev =~ ^[Yy]$ ]]; then
    echo "🛠️ Installing development dependencies..."
    pip install -r requirements-dev.txt
    
    # Setup pre-commit hooks
    if command -v pre-commit &> /dev/null; then
        echo "🔗 Setting up pre-commit hooks..."
        pre-commit install
    fi
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "🎯 Quick start:"
echo "   source .venv/bin/activate"
echo "   ercot-crawler --help"
echo ""
echo "📖 Example usage:"
echo "   ercot-crawler --out ./data --current --years 2024 2025"
echo ""
echo "📁 Example output structure:"
echo "   ./data/"
echo "   ├── raw/          # Original downloaded files"
echo "   ├── processed/    # Converted markdown files"
echo "   ├── chunks/       # RAG-ready JSONL files"
echo "   └── manifest.csv  # Processing summary"
echo ""

# Test installation
echo "🧪 Testing installation..."
if ercot-crawler --help > /dev/null 2>&1; then
    echo "✅ Installation test passed!"
else
    echo "❌ Installation test failed. Please check for errors above."
    exit 1
fi
