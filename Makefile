# ERCOT Crawler Makefile

.PHONY: help install install-dev test lint format clean build docs run-example

# Default target
help:
	@echo "ERCOT Crawler Development Commands"
	@echo "=================================="
	@echo ""
	@echo "Setup:"
	@echo "  install      Install package and dependencies"
	@echo "  install-dev  Install with development dependencies"
	@echo ""
	@echo "Development:"
	@echo "  test         Run test suite"
	@echo "  lint         Run linting checks"
	@echo "  format       Format code with black and isort"
	@echo "  type-check   Run type checking with mypy"
	@echo ""
	@echo "Build:"
	@echo "  clean        Clean build artifacts"
	@echo "  build        Build distribution packages"
	@echo "  docs         Build documentation"
	@echo ""
	@echo "Examples:"
	@echo "  run-example  Run usage examples"
	@echo "  demo         Run a demo crawl"

# Installation targets
install:
	pip install -e .

install-dev:
	pip install -e .
	pip install -r requirements-dev.txt
	pre-commit install

# Development targets
test:
	pytest tests/ -v
	
test-cov:
	pytest tests/ --cov=src/ercot_crawler --cov-report=html --cov-report=term

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/ examples/
	isort src/ tests/ examples/

type-check:
	mypy src/

# Build targets
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

docs:
	@echo "Documentation available in docs/ directory"
	@echo "README: docs/README.md"

# Example targets
run-example:
	python examples/usage_examples.py

demo:
	@echo "Running demo crawl (current guides only)..."
	@mkdir -p demo_output
	ercot-crawler --out ./demo_output --current --max-chars 1000 --delay 1.0
	@echo ""
	@echo "Demo complete! Check demo_output/ for results."
	@echo "JSONL files: demo_output/chunks/"
	@echo "Manifest: demo_output/manifest.csv"

# Quality checks
check-all: format lint test
	@echo "All quality checks passed!"

# Development workflow
dev-setup: install-dev
	@echo "Development environment ready!"
	@echo "Try: make demo"

# Quick test of installation
verify:
	ercot-crawler --help
	python -c "from ercot_crawler import ERCOTScraper, Config; print('✅ Import successful')"
	@echo "✅ Installation verified"

# Show project stats
stats:
	@echo "Project Statistics"
	@echo "=================="
	@echo "Python files:"
	@find src/ -name "*.py" | wc -l
	@echo "Lines of code:"
	@find src/ -name "*.py" -exec wc -l {} + | tail -1
	@echo "Test files:"
	@find tests/ -name "*.py" | wc -l
	@echo "Dependencies:"
	@grep -c "^[a-zA-Z]" requirements.txt
