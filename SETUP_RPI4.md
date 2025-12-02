# Raspberry Pi 4 Setup Guide

Complete setup guide for flashing and deploying the Medifocal Autoclave Sync system on Raspberry Pi 4.

## Prerequisites

- Raspberry Pi 4 B
- MicroSD card (16GB+ recommended)
- USB Multiplexer (USB Mux)
- USB Flash Drive (FAT32 formatted)
- Computer with SD card reader
- Raspberry Pi Imager (download from https://www.raspberrypi.com/software/)

## Step 1: Flash Raspberry Pi OS

1. **Download Raspberry Pi Imager**
   - Visit: https://www.raspberrypi.com/software/
   - Download for your operating system

2. **Launch Raspberry Pi Imager**

3. **Select OS**
   - Click "Choose OS"
   - Select "Raspberry Pi OS (other)"
   - Choose "Raspberry Pi OS Lite (64-bit)" (recommended) or "Raspberry Pi OS (64-bit)"

4. **Configure Settings** (Click gear icon ⚙️)
   - **Hostname**: `medifocal-dev`
   - **Enable SSH**: ✅ Yes
   - **Username**: `medifocal`
   - **Password**: Set a secure password
   - **WiFi**: (Optional - Comitup will handle this)
   - **Locale**: Set your timezone

5. **Select SD Card**
   - Insert SD card
   - Click "Choose Storage"
   - Select your SD card

6. **Flash**
   - Click "Write"
   - Wait for completion (5-10 minutes)

## Step 2: Prepare Custom OS Files

1. **Clone Repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/medifocal-autoclave.git
   cd medifocal-autoclave
   ```

2. **Generate Setup Files**
   ```bash
   sudo ./create_custom_os.sh
   ```

   This creates files in `custom_os_image/` directory.

## Step 3: Copy Files to SD Card

1. **Mount SD Card**
   - On Linux: Usually auto-mounts at `/media/$USER/boot` and `/media/$USER/rootfs`
   - On macOS: Mounts as `boot` and `rootfs` volumes
   - On Windows: Shows as two drives

2. **Copy Setup Files**
   ```bash
   # Linux/macOS
   BOOT_DIR="/media/$USER/boot"  # or /Volumes/boot on macOS
   ROOT_DIR="/media/$USER/rootfs"  # or /Volumes/rootfs on macOS
   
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

3. **Unmount SD Card**
   ```bash
   # Linux
   sudo umount "$BOOT_DIR" "$ROOT_DIR"
   
   # macOS
   diskutil unmount boot
   diskutil unmount rootfs
   ```

## Step 4: First Boot

1. **Insert SD Card**
   - Insert SD card into Raspberry Pi 4
   - Connect power supply
   - Wait 30-60 seconds for boot

2. **Connect to Comitup Hotspot**
   - Look for WiFi network: `comitup-<nnn>` (e.g., `comitup-123`)
   - Connect to this network (no password, or use configured password)
   - Wait for connection

3. **Access Web Interface**
   - Open browser
   - Visit: `http://comitup-<nnn>.local`
   - Or: `http://10.41.0.1`
   - If neither works, use ZeroConf browser to find IP

4. **Configure WiFi**
   - Select your WiFi network from the list
   - Enter password
   - Click "Connect"
   - Wait for connection (LED will stop blinking)

## Step 5: Complete Setup

1. **Find Pi IP Address**
   - Check your router's admin page
   - Or use: `nmap -sn 192.168.0.0/24` (adjust network range)

2. **SSH into Pi**
   ```bash
   ssh medifocal@<pi-ip>
   # Use password you set in Raspberry Pi Imager
   ```

3. **Run Post-Install Script**
   ```bash
   sudo /boot/post-install.sh
   ```

   This will:
   - Install all dependencies
   - Install Comitup
   - Setup autoclave sync system
   - Configure systemd services
   - Setup cron for midnight sync

4. **Upload Firebase Service Account Key**
   ```bash
   # From your computer
   scp service-account.json medifocal@<pi-ip>:~/medifocal-autoclave/
   ```

5. **Verify Installation**
   ```bash
   # Check services
   sudo systemctl status comitup
   sudo systemctl status autoclave-remote
   
   # Check logs
   sudo journalctl -u autoclave-remote -f
   ```

## Step 6: Hardware Connection

1. **Connect USB Mux**
   - SELECT pin → GPIO 17 (Physical Pin 11)
   - GND → GND (Physical Pin 6)
   - Port A → Autoclave
   - Port B → Raspberry Pi USB port

2. **Insert USB Drive**
   - Format as FAT32
   - Label as "AUTOCLAVE" (optional)
   - Insert into USB Mux Port A (Autoclave side)

3. **Test GPIO**
   ```bash
   sudo gpiodetect
   sudo gpioset gpiochip0 17=1
   sleep 1
   sudo gpioset gpiochip0 17=0
   ```

## Verification

1. **Check Services**
   ```bash
   sudo systemctl status comitup
   sudo systemctl status autoclave-remote
   ```

2. **Test Sync**
   ```bash
   sudo python3 ~/medifocal-autoclave/scripts/autoclave_sync.py
   ```

3. **Check Remote Control**
   - Visit: https://medifocal.web.app
   - Click "Trigger Sync Now"
   - Check sync history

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

### Cannot SSH

- Check if SSH is enabled: `sudo systemctl status ssh`
- Check firewall: `sudo ufw status`
- Verify IP address: `hostname -I`

### GPIO Not Working

```bash
# Check GPIO chip
sudo gpiodetect

# Test GPIO
sudo gpioset gpiochip0 17=1
sudo gpioget gpiochip0 17

# Check permissions
groups  # Should include gpio
```

### Sync Not Working

```bash
# Check Firebase key
ls -l ~/service-account.json

# Check service
sudo systemctl status autoclave-remote
sudo journalctl -u autoclave-remote -f

# Test manually
sudo python3 ~/medifocal-autoclave/scripts/autoclave_sync.py
```

## Next Steps

- Configure automatic midnight sync (already set up)
- Set up remote control web interface
- Monitor sync history at https://medifocal.web.app

## Support

- GitHub Issues: https://github.com/YOUR_USERNAME/medifocal-autoclave/issues
- Documentation: See `docs/` directory
- Comitup: https://davesteele.github.io/comitup/

