# Medifocal Autoclave Sync System

A complete Raspberry Pi 4 solution for automatically syncing USB files from an autoclave to Firebase Storage, with remote control capabilities.

## Features

- 🔄 **Automatic USB File Sync** - Syncs files from USB drive to Firebase Storage
- 🔌 **USB Mux Control** - GPIO-controlled USB multiplexer switching
- 📡 **WiFi Management** - Comitup integration (included) for easy headless WiFi setup
- 🌐 **Remote Control** - Firebase-based remote triggering and status monitoring
- ⏰ **Scheduled Syncs** - Automatic midnight sync via cron
- 📊 **Detailed Reporting** - Step-by-step sync progress and history
- 🖥️ **Custom OS Image** - Ready-to-flash Raspberry Pi OS with everything pre-configured

## Quick Start

### Option 1: Custom OS Image (Recommended for Raspberry Pi 4)

1. **Flash Raspberry Pi OS**
   ```bash
   # Use Raspberry Pi Imager
   # Select: Raspberry Pi OS Lite (64-bit)
   # Configure:
   #   - Hostname: medifocal-dev
   #   - Enable SSH
   #   - Username: medifocal
   #   - Set password
   ```

2. **Prepare Custom OS Files**
   ```bash
   git clone https://github.com/YOUR_USERNAME/medifocal-autoclave.git
   cd medifocal-autoclave
   sudo ./create_custom_os.sh
   ```

3. **Copy to SD Card**
   ```bash
   # Mount SD card
   BOOT_DIR="/media/$USER/boot"
   
   # Copy setup files
   sudo cp custom_os_image/post-install.sh "$BOOT_DIR/"
   sudo cp custom_os_image/comitup-autoclave-firstboot.service "$BOOT_DIR/../rootfs/etc/systemd/system/"
   
   # Copy project files
   sudo mkdir -p "$BOOT_DIR/medifocal-autoclave"
   sudo cp -r scripts "$BOOT_DIR/medifocal-autoclave/"
   sudo cp -r comitup "$BOOT_DIR/medifocal-autoclave/"
   ```

4. **Boot and Configure**
   - Insert SD card and power on
   - Connect to Comitup hotspot: `comitup-<nnn>`
   - Visit: `http://comitup-<nnn>.local`
   - Configure WiFi
   - SSH in and run: `sudo /boot/post-install.sh`

### Option 2: Manual Setup

1. **Flash Raspberry Pi OS** to SD card
2. **SSH into Pi**
   ```bash
   ssh medifocal@<pi-ip>
   ```

3. **Clone and Setup**
   ```bash
   git clone https://github.com/YOUR_USERNAME/medifocal-autoclave.git
   cd medifocal-autoclave
   sudo ./setup.sh
   ```

4. **Configure Firebase**
   ```bash
   # Upload service account key
   scp service-account.json medifocal@<pi-ip>:~/medifocal-autoclave/
   ```

## Hardware Requirements

- **Raspberry Pi 4 B** (recommended) or Raspberry Pi Zero 2 W
- **USB Multiplexer** (USB Mux) with SELECT pin control
- **USB Flash Drive** (formatted as FAT32, labeled "AUTOCLAVE")
- **GPIO Connection**: GPIO 17 (BCM) / Physical Pin 11

## Wiring

```
USB Mux SELECT Pin → GPIO 17 (Physical Pin 11)
USB Mux GND → GND (Physical Pin 6)
USB Mux Port A → Autoclave
USB Mux Port B → Raspberry Pi USB Port
```

See `docs/WIRING_DIAGRAM.txt` for detailed wiring diagram.

## Configuration

### Firebase Setup

1. Create Firebase project at https://console.firebase.google.com/
2. Enable Firebase Storage
3. Download service account key
4. Place at: `/home/medifocal/service-account.json`

### WiFi Configuration

**Using Comitup (Automatic):**
- Connect to `comitup-<nnn>` hotspot
- Visit web interface to configure WiFi

**Manual:**
```bash
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"
```

## Usage

### Automatic Sync

Files automatically sync at midnight (00:00) daily.

### Remote Trigger

1. **Web Interface**: https://medifocal.web.app
2. **HTTP API**: `curl http://<pi-ip>:8080/trigger`
3. **Firebase Firestore**: Add command to `commands` collection

### Manual Sync

```bash
sudo python3 /home/medifocal/medifocal-autoclave/scripts/autoclave_sync.py
```

## Services

- `comitup.service` - WiFi management
- `autoclave-remote.service` - Remote sync control (Firebase)
- `autoclave-sync-server.service` - HTTP API server (optional)

## Project Structure

```
medifocal-autoclave/
├── scripts/
│   ├── autoclave_sync.py          # Main sync script
│   ├── autoclave_sync_remote.py   # Remote control listener
│   └── autoclave_sync_server.py   # HTTP API server
├── comitup/                        # Comitup WiFi manager (included)
├── custom_os_image/                # Custom OS setup files
│   ├── post-install.sh            # Automated post-install script
│   └── INSTALLATION.md            # Installation guide
├── docs/                           # Documentation
├── public/                         # Web interface (Firebase Hosting)
├── setup.sh                        # Manual setup script
└── create_custom_os.sh             # Custom OS creation script
```

## Documentation

- **Quick Start**: `README_CUSTOM_OS.md`
- **Custom OS Setup**: `docs/CUSTOM_OS_SETUP.md`
- **Wiring Diagram**: `docs/WIRING_DIAGRAM.txt`
- **Raspberry Pi 4 Setup**: `docs/RASPBERRY_PI_4B_SETUP.md`

## Remote Control

Access the web interface at: https://medifocal.web.app

Features:
- View Pi status (online/offline)
- Trigger syncs remotely
- View detailed sync history
- See file lists and error messages

## Troubleshooting

### GPIO Issues
```bash
sudo gpiodetect
sudo gpioset gpiochip0 17=1
```

### WiFi Issues
```bash
sudo systemctl status comitup
sudo journalctl -u comitup -f
```

### Sync Issues
```bash
sudo systemctl status autoclave-remote
sudo journalctl -u autoclave-remote -f
```

## License

[Add your license here]

## Contributing

[Add contributing guidelines]

## Support

- Issues: https://github.com/YOUR_USERNAME/medifocal-autoclave/issues
- Firebase Console: https://console.firebase.google.com/
