#!/bin/bash
# Cloud deployment script for ERCOT Crawler

set -e

echo "🌥️ ERCOT Crawler Cloud Deployment"
echo "================================="

# Configuration
REPO_URL="${1:-https://github.com/your-username/ercot-crawler.git}"
OUTPUT_DIR="${2:-/opt/ercot_data}"
SCHEDULE="${3:-0 6 * * *}"  # Daily at 6 AM

echo "📋 Configuration:"
echo "  Repository: $REPO_URL"
echo "  Output Directory: $OUTPUT_DIR"
echo "  Schedule: $SCHEDULE"

# Update system
echo "📦 Updating system packages..."
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv git tesseract-ocr cron

# Create application directory
echo "📁 Setting up application directory..."
sudo mkdir -p /opt/ercot_crawler
sudo mkdir -p "$OUTPUT_DIR"
sudo chown $USER:$USER /opt/ercot_crawler "$OUTPUT_DIR"

# Clone repository
echo "📥 Cloning repository..."
cd /opt
git clone "$REPO_URL" ercot_crawler
cd ercot_crawler

# Setup Python environment
echo "🐍 Setting up Python environment..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# Create run script
echo "📜 Creating run script..."
cat > /opt/ercot_crawler/run_crawler.sh << EOF
#!/bin/bash
cd /opt/ercot_crawler
source .venv/bin/activate

# Run crawler with error handling
if ercot-crawler --out "$OUTPUT_DIR" --current --years \$(date +%Y) \$(((\$(date +%Y) - 1))) --delay 1.0; then
    echo "\$(date): Crawl completed successfully" >> "$OUTPUT_DIR/crawler.log"
else
    echo "\$(date): Crawl failed with exit code \$?" >> "$OUTPUT_DIR/crawler.log"
fi

# Optional: Upload to cloud storage (uncomment and configure)
# aws s3 sync "$OUTPUT_DIR" s3://your-bucket/ercot-data/
# gsutil -m rsync -r "$OUTPUT_DIR" gs://your-bucket/ercot-data/
EOF

chmod +x /opt/ercot_crawler/run_crawler.sh

# Setup cron job
echo "⏰ Setting up scheduled crawling..."
(crontab -l 2>/dev/null; echo "$SCHEDULE /opt/ercot_crawler/run_crawler.sh") | crontab -

# Create systemd service (optional)
echo "🔧 Creating systemd service..."
sudo tee /etc/systemd/system/ercot-crawler.service > /dev/null << EOF
[Unit]
Description=ERCOT Crawler Service
After=network.target

[Service]
Type=oneshot
User=$USER
WorkingDirectory=/opt/ercot_crawler
ExecStart=/opt/ercot_crawler/run_crawler.sh
StandardOutput=append:/var/log/ercot-crawler.log
StandardError=append:/var/log/ercot-crawler.log

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable ercot-crawler.service

echo ""
echo "✅ Cloud deployment complete!"
echo ""
echo "📊 Management commands:"
echo "  Manual run:     sudo systemctl start ercot-crawler"
echo "  Check status:   sudo systemctl status ercot-crawler"
echo "  View logs:      sudo journalctl -u ercot-crawler -f"
echo "  Check cron:     crontab -l"
echo ""
echo "📁 Data location: $OUTPUT_DIR"
echo "📜 Run script:    /opt/ercot_crawler/run_crawler.sh"
echo ""
echo "🔄 Next steps:"
echo "1. Test manual run: sudo systemctl start ercot-crawler"
echo "2. Configure cloud storage (if needed)"
echo "3. Set up monitoring/alerting"
