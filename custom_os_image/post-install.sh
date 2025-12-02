#!/bin/bash
# Post-install script for Medifocal Autoclave OS
# This runs on first boot after OS installation

set -e

echo "=========================================="
echo "MEDIFOCAL AUTOCLAVE OS - POST INSTALL"
echo "=========================================="
echo ""

# Configuration
PROJECT_DIR="/home/medifocal/medifocal-autoclave"
USER="medifocal"

# Step 1: Install system dependencies
echo "Step 1: Installing system dependencies..."
apt-get update -qq
apt-get install -y \
    python3-pip \
    gpiod \
    python3-libgpiod \
    network-manager \
    iw \
    curl \
    git \
    avahi-daemon \
    dnsmasq \
    hostapd \
    python3-gi \
    python3-cairo \
    python3-flask \
    python3-jinja2 \
    python3-networkmanager \
    python3-cachetools \
    2>&1 | grep -E "Setting up|already|done" || true
echo "✅ System dependencies installed"
echo ""

# Step 2: Install Comitup
echo "Step 2: Installing Comitup..."
if [ -d "$PROJECT_DIR/comitup" ]; then
    cd "$PROJECT_DIR/comitup"
    pip3 install -e . 2>&1 | tail -5
    systemctl enable comitup.service
    systemctl start comitup.service
    echo "✅ Comitup installed and started"
else
    echo "⚠️  Comitup directory not found, installing from GitHub..."
    cd /tmp
    git clone https://github.com/davesteele/comitup.git
    cd comitup
    pip3 install -e .
    systemctl enable comitup.service
    systemctl start comitup.service
    echo "✅ Comitup installed from GitHub"
fi
echo ""

# Step 3: Install Python packages for autoclave sync
echo "Step 3: Installing Python packages..."
pip3 install firebase-admin schedule requests 2>&1 | tail -3
echo "✅ Python packages installed"
echo ""

# Step 4: Copy autoclave sync scripts
echo "Step 4: Setting up autoclave sync scripts..."
if [ -d "$PROJECT_DIR/scripts" ]; then
    mkdir -p "$PROJECT_DIR/scripts"
    cp -r "$PROJECT_DIR/scripts"/* "$PROJECT_DIR/scripts/" 2>/dev/null || true
    chmod +x "$PROJECT_DIR/scripts"/*.py
    echo "✅ Scripts copied"
else
    echo "⚠️  Scripts directory not found"
fi
echo ""

# Step 5: Setup Firebase service account (if provided)
echo "Step 5: Checking Firebase service account..."
if [ -f "$PROJECT_DIR/service-account.json" ]; then
    cp "$PROJECT_DIR/service-account.json" "/home/$USER/service-account.json"
    chown "$USER:$USER" "/home/$USER/service-account.json"
    chmod 600 "/home/$USER/service-account.json"
    echo "✅ Firebase key configured"
else
    echo "⚠️  Firebase key not found"
    echo "   Place service-account.json in $PROJECT_DIR before first boot"
fi
echo ""

# Step 6: Setup systemd services
echo "Step 6: Setting up systemd services..."

# Autoclave sync remote service
cat > /etc/systemd/system/autoclave-remote.service << 'SERVICE_EOF'
[Unit]
Description=Autoclave Remote Control Service
After=network.target comitup.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/medifocal/medifocal-autoclave/scripts/autoclave_sync_remote.py
Restart=always
RestartSec=10
User=medifocal
WorkingDirectory=/home/medifocal/medifocal-autoclave/scripts
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SERVICE_EOF

# Autoclave sync server service (optional HTTP API)
cat > /etc/systemd/system/autoclave-sync-server.service << 'SERVER_EOF'
[Unit]
Description=Autoclave USB Sync Server
After=network.target comitup.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/medifocal/medifocal-autoclave/scripts/autoclave_sync_server.py
Restart=always
RestartSec=10
User=medifocal
WorkingDirectory=/home/medifocal/medifocal-autoclave/scripts
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SERVER_EOF

systemctl daemon-reload
systemctl enable autoclave-remote.service
echo "✅ Systemd services configured"
echo ""

# Step 7: Setup midnight sync cron
echo "Step 7: Setting up automatic midnight sync..."
(crontab -u "$USER" -l 2>/dev/null | grep -v "autoclave_sync.py"; echo "0 0 * * * sudo /usr/bin/python3 $PROJECT_DIR/scripts/autoclave_sync.py >> /var/log/autoclave_sync.log 2>&1") | crontab -u "$USER" -
echo "✅ Midnight sync scheduled"
echo ""

# Step 8: Configure GPIO permissions
echo "Step 8: Configuring GPIO permissions..."
if [ -e "/dev/gpiochip0" ]; then
    # Add user to gpio group if it exists
    if getent group gpio > /dev/null 2>&1; then
        usermod -a -G gpio "$USER"
    fi
    echo "✅ GPIO configured"
else
    echo "⚠️  GPIO chip not found"
fi
echo ""

# Step 9: Configure Comitup
echo "Step 9: Configuring Comitup..."
if [ -f "/etc/comitup.conf" ]; then
    # Backup original config
    cp /etc/comitup.conf /etc/comitup.conf.backup
    
    # Configure Comitup for autoclave sync
    cat >> /etc/comitup.conf << 'COMITUP_EOF'

# Medifocal Autoclave Configuration
external_callback: /usr/local/bin/comitup-autoclave-callback
COMITUP_EOF
    
    echo "✅ Comitup configured"
else
    echo "⚠️  Comitup config not found"
fi
echo ""

# Step 10: Create Comitup callback script
echo "Step 10: Creating Comitup callback..."
cat > /usr/local/bin/comitup-autoclave-callback << 'CALLBACK_EOF'
#!/bin/bash
# Comitup callback for Autoclave Sync
# Called when WiFi connection state changes

STATE="$1"

case "$STATE" in
    CONNECTED)
        echo "WiFi connected - starting autoclave services"
        systemctl start autoclave-remote.service || true
        systemctl start autoclave-sync-server.service || true
        ;;
    HOTSPOT|CONNECTING)
        echo "WiFi in hotspot/connecting mode"
        systemctl stop autoclave-remote.service || true
        systemctl stop autoclave-sync-server.service || true
        ;;
esac
CALLBACK_EOF

chmod +x /usr/local/bin/comitup-autoclave-callback
echo "✅ Callback script created"
echo ""

echo "=========================================="
echo "POST-INSTALL COMPLETE!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Connect to WiFi via Comitup hotspot:"
echo "     - SSID: comitup-<nnn>"
echo "     - Visit: http://comitup-<nnn>.local"
echo "  2. Configure WiFi connection"
echo "  3. Place Firebase service-account.json in:"
echo "     $PROJECT_DIR/service-account.json"
echo "  4. Reboot to start all services"
echo ""
echo "Services:"
echo "  • comitup.service - WiFi management"
echo "  • autoclave-remote.service - Remote sync control"
echo "  • autoclave-sync-server.service - HTTP API (optional)"
echo ""
