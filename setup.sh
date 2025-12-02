#!/bin/bash
# Complete setup script for Autoclave USB Sync Server

set -e  # Exit on error

echo "=========================================="
echo "AUTOCLAVE USB SYNC SERVER - SETUP"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run as root (use sudo)"
    exit 1
fi

# Configuration
SCRIPT_DIR="/home/medifocal"
SCRIPT_NAME="autoclave_sync_server.py"
SERVICE_NAME="autoclave-sync-server"

echo "Step 1: Installing system dependencies..."
echo "----------------------------------------"
apt-get update -qq
apt-get install -y python3-pip gpiod python3-libgpiod network-manager iw curl 2>&1 | grep -E "Setting up|already|done" || true
echo "✅ System dependencies installed"
echo ""

echo "Step 2: Installing Python packages..."
echo "----------------------------------------"
pip3 install firebase-admin schedule requests 2>&1 | tail -3
echo "✅ Python packages installed"
echo ""

echo "Step 3: Copying script..."
echo "----------------------------------------"
if [ -f "scripts/autoclave_sync_server.py" ]; then
    cp scripts/autoclave_sync_server.py "$SCRIPT_DIR/$SCRIPT_NAME"
    chmod +x "$SCRIPT_DIR/$SCRIPT_NAME"
    echo "✅ Script copied to $SCRIPT_DIR/$SCRIPT_NAME"
else
    echo "❌ Script not found! Make sure you're in the project directory"
    exit 1
fi
echo ""

echo "Step 4: Checking Firebase service account key..."
echo "----------------------------------------"
if [ -f "$SCRIPT_DIR/service-account.json" ]; then
    echo "✅ Firebase key found at $SCRIPT_DIR/service-account.json"
else
    echo "⚠️  Firebase key not found!"
    echo "   Please download from Firebase Console and place at:"
    echo "   $SCRIPT_DIR/service-account.json"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi
echo ""

echo "Step 5: Setting up WiFi connection..."
echo "----------------------------------------"
WIFI_SSID="Medifocal 5GHz"
WIFI_PASSWORD="demur52596uf"

# Check if NetworkManager is available
if command -v nmcli &> /dev/null; then
    echo "Using NetworkManager to connect to WiFi..."
    nmcli device wifi connect "$WIFI_SSID" password "$WIFI_PASSWORD" 2>&1 | head -5 || {
        echo "⚠️  WiFi connection failed. You may need to:"
        echo "   1. Check if network is in range"
        echo "   2. Verify SSID and password"
        echo "   3. Use 2.4GHz network if 5GHz doesn't work"
        echo "   4. Configure WiFi manually via raspi-config"
    }
else
    echo "⚠️  NetworkManager not available"
    echo "   Configure WiFi manually:"
    echo "   sudo raspi-config"
    echo "   OR edit /etc/wpa_supplicant/wpa_supplicant.conf"
fi
echo ""

echo "Step 6: Checking WiFi connection..."
echo "----------------------------------------"
sleep 3
if iwgetid -r &> /dev/null; then
    SSID=$(iwgetid -r)
    IP=$(hostname -I | awk '{print $1}')
    echo "✅ Connected to: $SSID"
    echo "✅ IP Address: $IP"
else
    echo "⚠️  Not connected to WiFi"
    echo "   Server will try to connect on startup"
fi
echo ""

echo "Step 7: Creating systemd service..."
echo "----------------------------------------"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Autoclave USB Sync Server
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 $SCRIPT_DIR/$SCRIPT_NAME
Restart=always
RestartSec=10
User=root
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

echo "✅ Service file created: $SERVICE_FILE"
echo ""

echo "Step 8: Enabling service..."
echo "----------------------------------------"
systemctl daemon-reload
systemctl enable "$SERVICE_NAME" 2>&1 | head -2
echo "✅ Service enabled (will start on boot)"
echo ""

echo "Step 9: Testing GPIO access..."
echo "----------------------------------------"
if [ -e "/dev/gpiochip0" ]; then
    echo "✅ GPIO chip found: /dev/gpiochip0"
    echo "   (Works for Raspberry Pi 4 B and Zero 2 W)"
    if gpioset gpiochip0 17=1 &> /dev/null; then
        sleep 1
        gpioset gpiochip0 17=0 &> /dev/null
        echo "✅ GPIO 17 test successful"
    else
        echo "⚠️  GPIO test failed (may need permissions)"
    fi
else
    echo "⚠️  GPIO chip not found"
fi
echo ""

echo "=========================================="
echo "SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Make sure Firebase key is at: $SCRIPT_DIR/service-account.json"
echo ""
echo "2. Start the server:"
echo "   sudo systemctl start $SERVICE_NAME"
echo ""
echo "3. Check status:"
echo "   sudo systemctl status $SERVICE_NAME"
echo ""
echo "4. View logs:"
echo "   sudo journalctl -u $SERVICE_NAME -f"
echo ""
echo "5. Find IP address:"
echo "   hostname -I"
echo ""
echo "6. Test remote trigger:"
echo "   curl http://<ip>:8080/status"
echo "   curl http://<ip>:8080/trigger"
echo ""
echo "The server will:"
echo "  • Connect to WiFi automatically"
echo "  • Run sync at midnight automatically"
echo "  • Accept remote triggers via HTTP API"
echo ""


