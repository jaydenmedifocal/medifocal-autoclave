# Raspberry Pi 4 B Setup Guide

## Overview

This guide is specifically for **Raspberry Pi 4 Model B**. The GPIO pinout is identical to Pi Zero 2 W, so the wiring is the same, but there are some differences in USB ports and power requirements.

## Hardware Differences from Pi Zero 2 W

### USB Ports
- **Raspberry Pi 4 B:** 4x USB-A ports
  - 2x USB 3.0 (blue) - Ports 1 & 2
  - 2x USB 2.0 (black) - Ports 3 & 4
- **Pi Zero 2 W:** 1x USB-A port (or USB-C with adapter)

### Power Requirements
- **Raspberry Pi 4 B:** Requires 5V/3A power supply (official supply recommended)
- **Pi Zero 2 W:** Requires 5V/2.5A power supply

### GPIO
- **Same pinout** - GPIO 17 is still on Physical Pin 11
- **Same gpiochip** - Uses `/dev/gpiochip0`
- **No code changes needed!**

## Wiring Instructions

### GPIO Connections (Same as Pi Zero 2 W)

| USB Mux Pin | Raspberry Pi 4 B Pin | Function |
|-------------|----------------------|----------|
| **VCC** | **Pin 2 (5V)** | Power |
| **GND** | **Pin 6 (GND)** | Ground |
| **OE** | **Pin 6 (GND)** | Enable (shared with GND) |
| **S** | **Pin 11 (GPIO 17)** | Control |

### USB Connection

**Connect USB Mux to Raspberry Pi 4 B:**

1. **USB Mux Port:** "Micro USB B" (Port B on Mux)
2. **Raspberry Pi 4 B Port:** Any USB-A port (recommend USB 2.0 port)
3. **Cable:** Standard USB-A to Micro-USB-B cable

**Recommended:** Use a **USB 2.0 port** (black) because:
- USB 2.0 is sufficient for USB stick data transfer
- Leaves USB 3.0 ports free for other devices
- More stable for this application

### Complete Wiring Diagram

```
USB Mux Board                    Raspberry Pi 4 B
┌─────────────┐                 ┌──────────────────┐
│             │                 │                  │
│  VCC ───────┼─────────────────┤ Pin 2 (5V)      │
│             │                 │                  │
│  GND ───────┼─────────────────┤ Pin 6 (GND)     │
│             │                 │                  │
│  OE  ───────┼─────────────────┤ Pin 6 (GND)     │ (shared)
│             │                 │                  │
│  S   ───────┼─────────────────┤ Pin 11 (GPIO17) │
│             │                 │                  │
│  Micro USB B┼──USB Cable──────┤ USB-A Port      │
│  (Port B)   │                 │ (USB 2.0 rec.)  │
│             │                 │                  │
└─────────────┘                 └──────────────────┘
```

## Software Setup

### 1. Install Dependencies

```bash
sudo apt-get update
sudo apt-get install -y python3-pip gpiod python3-libgpiod network-manager
pip3 install firebase-admin schedule requests
```

### 2. Verify GPIO

```bash
# Check GPIO chip (should show gpiochip0)
sudo gpiodetect

# Test GPIO 17
sudo gpioset gpiochip0 17=1
sleep 1
sudo gpioset gpiochip0 17=0
```

### 3. Configure WiFi

Raspberry Pi 4 B has better WiFi than Pi Zero 2 W:
- Supports both 2.4GHz and 5GHz
- Better range and speed
- Use 5GHz if available for faster uploads

```bash
# Connect to WiFi
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"

# Or configure via raspi-config
sudo raspi-config
# Navigate to: System Options > Wireless LAN
```

### 4. Upload Code

The code works **as-is** - no changes needed! Just upload:

```bash
# From your computer
scp scripts/autoclave_sync.py pi@<pi-ip>:~/medifocal-autoclave/
scp scripts/autoclave_sync_server.py pi@<pi-ip>:~/medifocal-autoclave/
scp setup.sh pi@<pi-ip>:~/medifocal-autoclave/
```

### 5. Run Setup

```bash
# On Raspberry Pi 4 B
cd ~/medifocal-autoclave
chmod +x *.sh *.py
sudo ./setup.sh
```

## Configuration

The default configuration works for Raspberry Pi 4 B:

```python
GPIO_CHIP = "/dev/gpiochip0"  # ✅ Same as Pi Zero 2 W
GPIO_LINE = 17                 # ✅ Same as Pi Zero 2 W
```

**No changes needed!**

## Testing

### Test GPIO Control

```bash
# Switch to Raspberry Pi (HIGH)
sudo gpioset gpiochip0 17=1

# Check if USB stick is visible
lsblk

# Switch back to Autoclave (LOW)
sudo gpioset gpiochip0 17=0
```

### Test Sync

```bash
# Run sync manually
sudo python3 ~/medifocal-autoclave/autoclave_sync.py
```

### Test Web Server

```bash
# Start server
sudo python3 ~/medifocal-autoclave/autoclave_sync_server.py

# In another terminal, test API
curl http://<pi-ip>:8080/status
curl http://<pi-ip>:8080/trigger
```

## Advantages of Pi 4 B

1. **More USB Ports:** 4x USB-A ports (vs 1 on Pi Zero)
2. **Better Performance:** Faster CPU, more RAM
3. **Better WiFi:** Improved range and speed
4. **USB 3.0 Support:** For future expansion
5. **More Stable:** Better power management

## Troubleshooting

### USB Port Not Working
- Try a different USB port
- Check USB cable
- Verify USB Mux is powered (check VCC connection)

### GPIO Not Working
```bash
# Check GPIO chip
sudo gpiodetect

# Check permissions
sudo gpioset gpiochip0 17=1
```

### WiFi Issues
- Pi 4 B supports 5GHz - use it if available
- Check WiFi credentials
- Verify network range

## Summary

✅ **GPIO wiring is identical to Pi Zero 2 W**
✅ **Code works without changes**
✅ **Use any USB-A port (recommend USB 2.0)**
✅ **Better performance than Pi Zero 2 W**

The main advantage of Pi 4 B is more USB ports and better performance. Everything else is the same!





