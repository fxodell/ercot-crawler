# Use Python 3.11 slim image
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt requirements-dev.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Install the package
RUN pip install -e .

# Create data directory
RUN mkdir -p /app/data

# Set environment variables
ENV ERCOT_OUTPUT_DIR=/app/data
ENV ERCOT_DELAY=1.0
ENV ERCOT_OBEY_ROBOTS=true

# Default command
CMD ["ercot-crawler", "--help"]
