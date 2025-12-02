# Custom Raspberry Pi OS with Comitup and Autoclave Sync

This project includes a complete custom Raspberry Pi OS setup that integrates:
- **Comitup** (from davesteele/comitup) - WiFi connection manager
- **Autoclave Sync** - USB file sync to Firebase
- **Remote Control** - Firebase-based remote control

## Quick Start

### 1. Prepare Setup Files

```bash
# Run the custom OS creation script
sudo ./create_custom_os.sh
```

This creates files in `custom_os_image/` directory.

### 2. Flash Raspberry Pi OS

1. Use **Raspberry Pi Imager** to flash Raspberry Pi OS Lite to SD card
2. Configure before writing:
   - Hostname: `medifocal-dev`
   - Enable SSH
   - Username: `medifocal`
   - Set password

### 3. Copy Files to SD Card

After flashing, mount the SD card and copy files:

```bash
# Mount SD card (adjust paths as needed)
BOOT_DIR="/media/$USER/boot"
ROOT_DIR="/media/$USER/rootfs"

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

### 4. Boot and Configure

1. **Insert SD card and power on Raspberry Pi**
2. **Wait for Comitup hotspot** (about 30-60 seconds)
   - Look for WiFi network: `comitup-<nnn>` (e.g., `comitup-123`)
3. **Connect to hotspot**
   - Connect your phone/laptop to `comitup-<nnn>` network
   - No password required (or use password if configured)
4. **Open web interface**
   - Visit: `http://comitup-<nnn>.local` or `http://10.41.0.1`
   - Or use ZeroConf browser to find the IP
5. **Configure WiFi**
   - Select your WiFi network from the list
   - Enter password
   - Click "Connect"
   - Wait for connection (LED will stop blinking)

### 5. Complete Setup

```bash
# SSH into the Pi (use the IP from your router or check Comitup status)
ssh medifocal@<pi-ip>

# Run post-install script
sudo /boot/post-install.sh

# Upload Firebase service account key
# (from your computer)
scp service-account.json medifocal@<pi-ip>:~/medifocal-autoclave/
```

### 6. Verify Installation

```bash
# Check services
sudo systemctl status comitup
sudo systemctl status autoclave-remote

# Check logs
sudo journalctl -u autoclave-remote -f
```

## What Gets Installed

### Comitup
- WiFi connection manager
- Creates hotspot for initial setup
- Web interface for WiFi configuration
- Auto-connects to known networks
- Falls back to hotspot if no network available

### Autoclave Sync
- USB file sync to Firebase Storage
- GPIO control for USB Mux (GPIO 17)
- Automatic midnight sync (cron)
- Remote control via Firebase Firestore

### Services
- `comitup.service` - WiFi management
- `autoclave-remote.service` - Remote sync control
- `autoclave-sync-server.service` - HTTP API (optional)

## WiFi Management

### Using Comitup (Recommended)

Comitup automatically:
- Creates hotspot on first boot
- Allows WiFi configuration via web interface
- Remembers multiple networks
- Auto-connects to known networks
- Falls back to hotspot if needed

### Manual WiFi Configuration

```bash
# Using NetworkManager
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"

# Or edit wpa_supplicant
sudo nano /etc/wpa_supplicant/wpa_supplicant.conf
```

## Remote Control

Once connected to WiFi, access the system:

1. **Web Interface**: https://medifocal.web.app
   - View Pi status
   - Trigger syncs remotely
   - View sync history

2. **SSH**: `ssh medifocal@<pi-ip>`

3. **HTTP API** (if enabled):
   ```bash
   curl http://<pi-ip>:8080/status
   curl http://<pi-ip>:8080/trigger
   ```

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

- Check if visible: `iwlist wlan0 scan | grep comitup`
- Try direct IP: `http://10.41.0.1`
- Check NetworkManager: `sudo systemctl status NetworkManager`

### Autoclave Sync Issues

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

## File Structure

```
/home/medifocal/medifocal-autoclave/
├── scripts/
│   ├── autoclave_sync.py          # Main sync script
│   ├── autoclave_sync_remote.py   # Remote control listener
│   └── autoclave_sync_server.py   # HTTP API server
├── comitup/                        # Comitup source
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

## Security

1. **Firebase Key**: Keep `service-account.json` secure (chmod 600)
2. **SSH**: Change default password, use SSH keys
3. **Comitup**: Set hotspot password in `/etc/comitup.conf`
4. **Firewall**: Consider enabling `ufw`

## Documentation

- **Custom OS Setup**: `docs/CUSTOM_OS_SETUP.md`
- **Comitup**: https://davesteele.github.io/comitup/
- **Autoclave Sync**: See main `README.md`

## Support

- Comitup Issues: https://github.com/davesteele/comitup/issues
- Autoclave Sync: See project issues
- Firebase: https://console.firebase.google.com/

