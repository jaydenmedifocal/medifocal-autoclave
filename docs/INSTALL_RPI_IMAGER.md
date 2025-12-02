# Installing Raspberry Pi Imager on Linux

## Check if Already Installed

```bash
which rpi-imager
rpi-imager --version
```

## Installation Methods

### Method 1: Official .deb Package (Recommended)

**For Debian/Ubuntu-based systems:**

1. **Download the latest .deb package:**
   ```bash
   wget https://downloads.raspberrypi.org/imager/imager_latest_amd64.deb
   ```
   
   Or for 32-bit:
   ```bash
   wget https://downloads.raspberrypi.org/imager/imager_latest_i386.deb
   ```

2. **Install:**
   ```bash
   sudo apt install ./imager_latest_amd64.deb
   ```

3. **Launch:**
   ```bash
   rpi-imager
   ```

### Method 2: AppImage (Universal)

1. **Download AppImage:**
   ```bash
   wget https://downloads.raspberrypi.org/imager/imager_latest_amd64.AppImage
   chmod +x imager_latest_amd64.AppImage
   ```

2. **Run:**
   ```bash
   ./imager_latest_amd64.AppImage
   ```

### Method 3: Snap (If Available)

```bash
sudo snap install rpi-imager
```

### Method 4: Flatpak (If Available)

```bash
flatpak install flathub org.raspberrypi.rpi-imager
flatpak run org.raspberrypi.rpi-imager
```

## What Raspberry Pi Imager Does

Raspberry Pi Imager is the official tool to:
- Download Raspberry Pi OS images
- Write images to SD cards
- Configure WiFi, SSH, and other settings before first boot
- Flash SD cards for Raspberry Pi

## For Your Project

You'll need Raspberry Pi Imager to:
1. Flash Raspberry Pi OS to SD card for Raspberry Pi Zero 2 W
2. Configure WiFi settings (optional - can do later)
3. Enable SSH (for remote access)

## Quick Setup Steps

1. **Download Raspberry Pi OS:**
   - Use Imager to download "Raspberry Pi OS (32-bit)" or "Raspberry Pi OS Lite"

2. **Configure before writing:**
   - Click gear icon (⚙️) in Imager
   - Set hostname: `autoclave-sync`
   - Enable SSH
   - Set username/password
   - Configure WiFi (optional)

3. **Write to SD card:**
   - Insert SD card
   - Select SD card in Imager
   - Click "Write"

4. **Boot Raspberry Pi:**
   - Insert SD card into Raspberry Pi Zero 2 W
   - Power on
   - Wait for boot

5. **SSH in:**
   ```bash
   ssh pi@autoclave-sync.local
   # or
   ssh pi@<raspberry-pi-ip>
   ```

## Alternative: Manual Image Download

If you can't install Imager, you can manually download and write:

```bash
# Download image
wget https://downloads.raspberrypi.org/raspios_lite_armhf/images/raspios_lite_armhf-2024-01-12/2024-01-12-raspios-bullseye-armhf-lite.img.xz

# Extract
unxz 2024-01-12-raspios-bullseye-armhf-lite.img.xz

# Write to SD card (replace /dev/sdX with your SD card)
sudo dd if=2024-01-12-raspios-bullseye-armhf-lite.img of=/dev/sdX bs=4M status=progress
```

## Links

- **Official Download:** https://www.raspberrypi.com/software/
- **GitHub:** https://github.com/raspberrypi/rpi-imager
- **Documentation:** https://www.raspberrypi.com/documentation/computers/getting-started.html






