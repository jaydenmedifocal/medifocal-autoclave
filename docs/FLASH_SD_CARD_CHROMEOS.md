# Flashing SD Card on Chrome OS Flex

## Problem
Chrome OS Flex may not allow the Linux container to access USB storage devices directly. The SD card may not appear in `lsblk` or `/dev/sd*`.

## Solution Options

### Option 1: Use Chrome OS Files App (Easiest)

1. **Check if SD card is visible:**
   - Open Chrome OS Files app (Files icon in launcher)
   - Look for "SD Card" or "USB Drive" in the sidebar
   - If visible, you can access files but may not be able to flash directly

2. **Use Chrome OS to download image:**
   - Download Raspberry Pi OS image from: https://www.raspberrypi.com/software/operating-systems/
   - Or use Raspberry Pi Imager from Chrome Web Store (if available)

### Option 2: Use Different Computer (Recommended)

**Best approach:** Use a Windows, Mac, or full Linux computer to flash the SD card:

1. **Download Raspberry Pi Imager:**
   - Windows: https://downloads.raspberrypi.org/imager/imager_latest.exe
   - Mac: https://downloads.raspberrypi.org/imager/imager_latest.dmg
   - Linux: Use the .deb package we installed

2. **Flash on that computer:**
   - Insert SD card
   - Open Raspberry Pi Imager
   - Choose OS: "Raspberry Pi OS (32-bit)" or "Raspberry Pi OS Lite"
   - Choose SD Card: Select your SD card
   - Configure (gear icon):
     - Hostname: `autoclave-sync`
     - Enable SSH
     - Username: `pi`
     - Password: (set your password)
     - WiFi: Optional (can configure later)
   - Click "Write"

3. **After flashing:**
   - Eject SD card safely
   - Insert into Raspberry Pi Zero 2 W
   - Power on

### Option 3: Manual Command-Line (If SD Card is Detected)

**Only if the SD card appears in `/dev/sdX`:**

```bash
# 1. Download Raspberry Pi OS image
cd ~/Downloads
wget https://downloads.raspberrypi.org/raspios_lite_armhf/images/raspios_lite_armhf-2024-01-12/2024-01-12-raspios-bullseye-armhf-lite.img.xz

# 2. Extract
unxz 2024-01-12-raspios-bullseye-armhf-lite.img.xz

# 3. Find your SD card (REPLACE /dev/sdX with actual device)
# WARNING: Make sure you identify the correct device!
lsblk
# Look for your SD card (usually /dev/sdb or /dev/sdc)

# 4. Unmount if mounted
sudo umount /dev/sdX*  # Replace X with your device letter

# 5. Write image (REPLACE /dev/sdX with your device)
# WARNING: This will ERASE everything on the device!
sudo dd if=2024-01-12-raspios-bullseye-armhf-lite.img of=/dev/sdX bs=4M status=progress oflag=sync

# 6. Sync and eject
sync
sudo eject /dev/sdX
```

### Option 4: Use Balena Etcher (Alternative GUI Tool)

1. **Download Balena Etcher:**
   - Chrome Web Store: https://chrome.google.com/webstore (search "Balena Etcher")
   - Or use web version: https://etcher.balena.io/

2. **Flash using Etcher:**
   - Select Raspberry Pi OS image
   - Select SD card
   - Click "Flash"

## Recommended Approach

**For Chrome OS Flex users, I recommend:**

1. **Use a different computer** (Windows/Mac/Linux) with Raspberry Pi Imager
2. **Or use Chrome OS Files app** to check if SD card is accessible
3. **Configure WiFi and SSH after first boot** if you can't configure in Imager

## After Flashing

Once the SD card is flashed and inserted into Raspberry Pi Zero 2 W:

1. **Power on Raspberry Pi**
2. **Wait for boot** (LED should blink, then steady)
3. **Find IP address:**
   - Check router admin page
   - Or use: `nmap -sn 192.168.1.0/24` (adjust network range)
4. **SSH in:**
   ```bash
   ssh pi@<raspberry-pi-ip>
   # or if hostname works:
   ssh pi@autoclave-sync.local
   ```
5. **Run setup script:**
   ```bash
   cd ~/medifocal-autoclave
   sudo ./setup.sh
   ```

## Troubleshooting

**SD card not detected:**
- Try different USB port
- Try different SD card reader
- Check if SD card is locked (physical switch on side)
- Use a different computer

**Raspberry Pi Imager GUI not working:**
- Chrome OS Flex Linux container may not support GUI apps
- Use command-line method or different computer

**Can't SSH to Raspberry Pi:**
- Make sure SSH is enabled (create `ssh` file in boot partition)
- Check WiFi connection
- Verify IP address






