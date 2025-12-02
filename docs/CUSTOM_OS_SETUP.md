# Custom Raspberry Pi OS with Comitup and Autoclave Sync

This guide explains how to create a custom Raspberry Pi OS image that includes:
- **Comitup**: WiFi connection manager for headless setup
- **Autoclave Sync**: Automatic USB file sync to Firebase
- **Remote Control**: Firebase-based remote control system

## Overview

The custom OS setup integrates:
1. **Comitup** - Manages WiFi connections, creates hotspot for initial setup
2. **Autoclave Sync** - Syncs USB files to Firebase Storage
3. **Remote Control** - Allows remote triggering via Firebase Firestore

## Quick Start

### Option 1: Automated Setup (Recommended)

```bash
# Run the custom OS creation script
sudo ./create_custom_os.sh

# Follow the prompts to prepare files for SD card
```

### Option 2: Manual Setup

1. **Flash Raspberry Pi OS**
   - Use Raspberry Pi Imager
   - Select "Raspberry Pi OS Lite"
   - Configure:
     - Hostname: `medifocal-dev`
     - Enable SSH
     - Username: `medifocal`
     - Set password

2. **Copy Files to SD Card**
   ```bash
   # Mount SD card (usually /media/user/boot and /media/user/rootfs)
   BOOT_DIR="/media/user/boot"
   ROOT_DIR="/media/user/rootfs"
   
   # Copy post-install script
   sudo cp custom_os_image/post-install.sh "$BOOT_DIR/"
   
   # Copy first-boot service
   sudo mkdir -p "$ROOT_DIR/etc/systemd/system"
   sudo cp custom_os_image/comitup-autoclave-firstboot.service "$ROOT_DIR/etc/systemd/system/"
   
   # Copy project files
   sudo mkdir -p "$BOOT_DIR/medifocal-autoclave"
   sudo cp -r scripts "$BOOT_DIR/medifocal-autoclave/"
   sudo cp -r comitup "$BOOT_DIR/medifocal-autoclave/"
   ```

3. **Boot and Configure**
   - Insert SD card and power on
   - Wait for Comitup hotspot: `comitup-<nnn>`
   - Connect to hotspot
   - Visit: `http://comitup-<nnn>.local`
   - Select WiFi network and connect

4. **Complete Setup**
   ```bash
   # SSH into Pi
   ssh medifocal@<pi-ip>
   
   # Run post-install
   sudo /boot/post-install.sh
   
   # Upload Firebase key
   scp service-account.json medifocal@<pi-ip>:~/medifocal-autoclave/
   ```

## What Gets Installed

### System Packages
- `python3-pip` - Python package manager
- `gpiod`, `python3-libgpiod` - GPIO control
- `network-manager` - Network management
- `avahi-daemon` - ZeroConf/Bonjour
- `dnsmasq`, `hostapd` - Hotspot support
- Python packages: `flask`, `jinja2`, `networkmanager`, etc.

### Comitup
- WiFi connection manager
- Creates hotspot for initial setup
- Web interface for WiFi configuration
- Auto-connects to known networks

### Autoclave Sync
- USB file sync to Firebase
- GPIO control for USB Mux
- Automatic midnight sync
- Remote control via Firebase

### Services
- `comitup.service` - WiFi management
- `autoclave-remote.service` - Remote sync control
- `autoclave-sync-server.service` - HTTP API (optional)

## WiFi Configuration

### Using Comitup (Automatic)

1. **First Boot**
   - Pi creates hotspot: `comitup-<nnn>`
   - Connect to this network
   - Visit: `http://comitup-<nnn>.local` or `http://10.41.0.1`
   - Select your WiFi network
   - Enter password and connect

2. **Subsequent Boots**
   - Comitup remembers networks
   - Auto-connects to known networks
   - Falls back to hotspot if no known network available

### Manual Configuration

```bash
# Using NetworkManager
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"

# Or edit wpa_supplicant
sudo nano /etc/wpa_supplicant/wpa_supplicant.conf
```

## Comitup Configuration

Edit `/etc/comitup.conf`:

```yaml
# Hotspot name
ap_name: comitup-<nnn>

# Optional: Set hotspot password
ap_password: yourpassword

# External callback for autoclave sync
external_callback: /usr/local/bin/comitup-autoclave-callback
```

The callback script automatically starts/stops autoclave services based on WiFi state.

## Troubleshooting

### Comitup Hotspot Not Appearing

```bash
# Check WiFi adapter
iwconfig

# Check Comitup service
sudo systemctl status comitup
sudo journalctl -u comitup -f

# Restart Comitup
sudo systemctl restart comitup
```

### Cannot Connect to Hotspot

- Check if hotspot is visible: `iwlist wlan0 scan | grep comitup`
- Try direct IP: `http://10.41.0.1`
- Check firewall: `sudo ufw status`
- Check NetworkManager: `sudo systemctl status NetworkManager`

### Autoclave Sync Not Working

```bash
# Check Firebase key
ls -l ~/service-account.json

# Check GPIO
sudo gpiodetect
sudo gpioset gpiochip0 17=1

# Check services
sudo systemctl status autoclave-remote
sudo journalctl -u autoclave-remote -f
```

### Services Not Starting

```bash
# Check all services
sudo systemctl status comitup
sudo systemctl status autoclave-remote
sudo systemctl status autoclave-sync-server

# View logs
sudo journalctl -u comitup -f
sudo journalctl -u autoclave-remote -f
```

## Remote Access

Once WiFi is configured, access the system:

1. **SSH**
   ```bash
   ssh medifocal@<pi-ip>
   ```

2. **Web Interface**
   - Visit: https://medifocal.web.app
   - Trigger syncs remotely
   - View sync history and status

3. **HTTP API** (if sync-server is enabled)
   ```bash
   curl http://<pi-ip>:8080/status
   curl http://<pi-ip>:8080/trigger
   ```

## File Structure

```
/home/medifocal/medifocal-autoclave/
├── scripts/
│   ├── autoclave_sync.py          # Main sync script
│   ├── autoclave_sync_remote.py   # Remote control listener
│   └── autoclave_sync_server.py   # HTTP API server
├── comitup/                        # Comitup source (if cloned)
├── service-account.json            # Firebase credentials
└── logs/                           # Sync logs
```

## Updating

### Update Comitup

```bash
cd ~/medifocal-autoclave/comitup
git pull
pip3 install -e .
sudo systemctl restart comitup
```

### Update Autoclave Sync

```bash
cd ~/medifocal-autoclave
git pull
sudo systemctl restart autoclave-remote
```

## Security Notes

1. **Firebase Key**: Keep `service-account.json` secure (chmod 600)
2. **SSH**: Change default password, consider SSH keys
3. **Comitup**: Set hotspot password in `/etc/comitup.conf`
4. **Firewall**: Consider enabling `ufw` for additional protection

## Support

- Comitup: https://davesteele.github.io/comitup/
- Autoclave Sync: See project README
- Firebase: https://console.firebase.google.com/

