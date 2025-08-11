"""Setup configuration for ERCOT Crawler."""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

# Read requirements
requirements_path = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_path.exists():
    requirements = [
        line.strip() 
        for line in requirements_path.read_text().splitlines() 
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="ercot-crawler",
    version="1.0.0",
    author="Mike ODell",
    author_email="mike@nfmconsulting.com",
    description="A robust scraper for ERCOT Nodal Operating Guides",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-username/ercot-crawler",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP :: Indexing/Search",
        "Topic :: Scientific/Engineering",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Text Processing :: Markup :: HTML",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0", 
            "black>=23.7.0",
            "isort>=5.12.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
            "pre-commit>=3.3.0",
        ],
        "docs": [
            "sphinx>=7.1.0",
            "sphinx-rtd-theme>=1.3.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "ercot-crawler=ercot_crawler.main:main",
        ],
    },
    keywords=[
        "ercot", "scraper", "crawler", "pdf", "rag", "nlp", 
        "document-processing", "texas", "electricity", "energy"
    ],
    project_urls={
        "Bug Reports": "https://github.com/your-username/ercot-crawler/issues",
        "Source": "https://github.com/your-username/ercot-crawler",
        "Documentation": "https://ercot-crawler.readthedocs.io/",
    },
)
