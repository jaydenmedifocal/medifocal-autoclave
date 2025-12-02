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
     - **Hostname**: `medifocal-autoclave`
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
