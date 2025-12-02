#!/bin/bash
# Create Custom Raspberry Pi OS Image with Comitup and Autoclave Sync
# This script prepares a custom OS image that includes:
# - Comitup for WiFi management
# - Autoclave sync system
# - All dependencies and services

set -e

echo "=========================================="
echo "CUSTOM RASPBERRY PI OS IMAGE CREATOR"
echo "Medifocal Autoclave Sync + Comitup"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run as root (use sudo)"
    exit 1
fi

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_DIR="$PROJECT_DIR/custom_os_image"
MOUNT_DIR="$IMAGE_DIR/mount"
BOOT_DIR="$MOUNT_DIR/boot"
ROOT_DIR="$MOUNT_DIR/root"

echo "Project directory: $PROJECT_DIR"
echo "Image directory: $IMAGE_DIR"
echo ""

# This script prepares files for custom OS setup
# It doesn't require an image file - it creates setup files for post-install

echo "Step 1: Preparing custom OS setup files..."
echo "----------------------------------------"
echo "This script prepares files for post-install setup on Raspberry Pi"
echo "You can use these files after flashing Raspberry Pi OS to SD card"
echo ""

# Create directories
mkdir -p "$IMAGE_DIR"

echo "Step 2: Preparing custom OS files..."
echo "----------------------------------------"

# Create post-install script
cat > "$IMAGE_DIR/post-install.sh" << 'POSTINSTALL_EOF'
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
POSTINSTALL_EOF

chmod +x "$IMAGE_DIR/post-install.sh"
echo "✅ Post-install script created"
echo ""

# Create first-boot service
cat > "$IMAGE_DIR/comitup-autoclave-firstboot.service" << 'FIRSTBOOT_EOF'
[Unit]
Description=Medifocal Autoclave First Boot Setup
After=network.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/medifocal-firstboot.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
FIRSTBOOT_EOF

echo "✅ First-boot service created"
echo ""

# Create installation instructions
cat > "$IMAGE_DIR/INSTALLATION.md" << 'INSTALL_EOF'
# Medifocal Autoclave Custom OS Installation

This custom Raspberry Pi OS image includes:
- **Comitup**: WiFi connection manager for easy headless setup
- **Autoclave Sync**: Automatic USB file sync to Firebase
- **Remote Control**: Firebase-based remote control system

## Installation Steps

### Method 1: Using Raspberry Pi Imager (Recommended)

1. **Download Raspberry Pi OS Lite** (or Full)
   - Use Raspberry Pi Imager
   - Select "Raspberry Pi OS (other)" > "Raspberry Pi OS Lite"

2. **Flash to SD Card**
   - Insert SD card
   - Click gear icon (⚙️) to configure:
     - **Hostname**: `medifocal-dev`
     - **Enable SSH**: Yes
     - **Username**: `medifocal`
     - **Password**: (set your password)
     - **WiFi**: (optional - Comitup will handle this)

3. **After Flashing**
   - Mount the SD card
   - Copy files from `custom_os_image/` to the SD card:
     ```bash
     # Copy post-install script
     sudo cp custom_os_image/post-install.sh /path/to/sd/boot/
     
     # Copy first-boot service
     sudo cp custom_os_image/comitup-autoclave-firstboot.service /path/to/sd/etc/systemd/system/
     ```

4. **Boot Raspberry Pi**
   - Insert SD card
   - Power on
   - Wait for Comitup hotspot to appear

5. **Connect and Configure**
   - Connect to WiFi network: `comitup-<nnn>`
   - Visit: `http://comitup-<nnn>.local` (or `http://10.41.0.1`)
   - Select your WiFi network and enter password
   - Wait for connection

6. **Complete Setup**
   - SSH into the Pi: `ssh medifocal@<pi-ip>`
   - Run post-install script:
     ```bash
     sudo /boot/post-install.sh
     ```
   - Place Firebase service account key:
     ```bash
     # Upload service-account.json
     scp service-account.json medifocal@<pi-ip>:~/medifocal-autoclave/
     ```

### Method 2: Manual Setup on Existing Pi

1. **Install Comitup**
   ```bash
   git clone https://github.com/davesteele/comitup.git
   cd comitup
   pip3 install -e .
   sudo systemctl enable comitup.service
   sudo systemctl start comitup.service
   ```

2. **Install Autoclave Sync**
   ```bash
   git clone <your-repo> ~/medifocal-autoclave
   cd ~/medifocal-autoclave
   sudo ./setup.sh
   ```

3. **Configure Firebase**
   - Place `service-account.json` in `~/medifocal-autoclave/`

## WiFi Configuration

### Using Comitup (Recommended)

1. **First Boot**
   - Pi creates hotspot: `comitup-<nnn>`
   - Connect to this network
   - Visit: `http://comitup-<nnn>.local`
   - Select WiFi network and connect

2. **Subsequent Connections**
   - Comitup remembers networks
   - Auto-connects to known networks
   - Falls back to hotspot if no known network available

### Manual WiFi Configuration

```bash
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"
```

## Services

- **comitup.service**: WiFi management
- **autoclave-remote.service**: Remote sync control (Firebase)
- **autoclave-sync-server.service**: HTTP API server (optional)

## Troubleshooting

### Comitup Hotspot Not Appearing
- Check WiFi adapter: `iwconfig`
- Check service: `sudo systemctl status comitup`
- Check logs: `sudo journalctl -u comitup -f`

### Autoclave Sync Not Working
- Check Firebase key: `ls -l ~/service-account.json`
- Check GPIO: `sudo gpiodetect`
- Check service: `sudo systemctl status autoclave-remote`
- Check logs: `sudo journalctl -u autoclave-remote -f`

### GPIO Issues
- Verify GPIO chip: `sudo gpiodetect`
- Test GPIO: `sudo gpioset gpiochip0 17=1`
- Check permissions: `groups` (should include gpio)

## Remote Control

Access the web interface at: https://medifocal.web.app

The Pi will:
- Automatically sync files at midnight
- Respond to remote sync commands via Firebase
- Provide detailed sync reports and status
INSTALL_EOF

echo "✅ Installation documentation created"
echo ""

# Create quick setup script
cat > "$IMAGE_DIR/quick-setup.sh" << 'QUICKSETUP_EOF'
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
QUICKSETUP_EOF

chmod +x "$IMAGE_DIR/quick-setup.sh"
echo "✅ Quick setup script created"
echo ""

echo "=========================================="
echo "CUSTOM OS IMAGE PREPARATION COMPLETE!"
echo "=========================================="
echo ""
echo "Files created in: $IMAGE_DIR"
echo ""
echo "Next steps:"
echo "  1. Flash Raspberry Pi OS to SD card"
echo "  2. Mount the SD card"
echo "  3. Copy files from $IMAGE_DIR to SD card:"
echo "     - post-install.sh → /boot/"
echo "     - comitup-autoclave-firstboot.service → /etc/systemd/system/"
echo "  4. Copy project files to SD card:"
echo "     - scripts/ → /boot/medifocal-autoclave/scripts/"
echo "     - comitup/ → /boot/medifocal-autoclave/comitup/"
echo "  5. Boot Raspberry Pi"
echo "  6. Connect to Comitup hotspot and configure WiFi"
echo "  7. SSH in and run: sudo /boot/post-install.sh"
echo ""
echo "See: $IMAGE_DIR/INSTALLATION.md for detailed instructions"
echo ""

