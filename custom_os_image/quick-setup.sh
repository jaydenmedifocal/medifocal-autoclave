#!/bin/bash
# Quick setup script to run on Raspberry Pi after first boot

set -e

echo "=========================================="
echo "MEDIFOCAL AUTOCLAVE - QUICK SETUP"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run as root (use sudo)"
    exit 1
fi

PROJECT_DIR="/home/medifocal/medifocal-autoclave"
mkdir -p "$PROJECT_DIR"

# Clone or copy project files
if [ -d "/boot/medifocal-autoclave" ]; then
    echo "Copying project files from boot partition..."
    cp -r /boot/medifocal-autoclave/* "$PROJECT_DIR/" 2>/dev/null || true
elif [ -d "$(dirname "$0")/.." ]; then
    echo "Copying project files from current directory..."
    cp -r "$(dirname "$0")/../"* "$PROJECT_DIR/" 2>/dev/null || true
fi

chown -R medifocal:medifocal "$PROJECT_DIR"

# Run post-install
if [ -f "/boot/post-install.sh" ]; then
    bash /boot/post-install.sh
elif [ -f "$(dirname "$0")/post-install.sh" ]; then
    bash "$(dirname "$0")/post-install.sh"
else
    echo "⚠️  Post-install script not found"
fi

echo ""
echo "✅ Quick setup complete!"
echo ""
