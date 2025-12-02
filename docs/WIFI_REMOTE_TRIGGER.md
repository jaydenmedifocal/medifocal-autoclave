# WiFi Remote Trigger Setup

## Overview

The sync server provides WiFi connectivity and a web API to manually trigger syncs remotely.

## Features

- ✅ **WiFi Connection**: Connects to "Medifocal 5GHz" network
- ✅ **Web API**: HTTP endpoints for triggering and status
- ✅ **Automatic Sync**: Still runs at midnight automatically
- ✅ **Remote Control**: Trigger sync from any device on network

## WiFi Configuration

**SSID:** `Medifocal 5GHz`  
**Password:** `demur52596uf`

**⚠️ Important Note:** Raspberry Pi Zero 2 W typically only supports **2.4GHz WiFi**, not 5GHz. If connection fails:
1. Check if your router also broadcasts a 2.4GHz network
2. Use the 2.4GHz network name instead
3. Or use a WiFi adapter that supports 5GHz

## Installation

### 1. Install Dependencies

```bash
sudo apt-get update
sudo apt-get install -y python3-pip network-manager iw
pip3 install firebase-admin schedule
```

### 2. Copy Script

```bash
cp scripts/autoclave_sync_server.py /home/pi/
chmod +x /home/pi/autoclave_sync_server.py
```

### 3. Configure WiFi (if needed)

**Option A: Using NetworkManager (recommended)**
```bash
sudo nmcli device wifi connect "Medifocal 5GHz" password "demur52596uf"
```

**Option B: Using wpa_supplicant**
Edit `/etc/wpa_supplicant/wpa_supplicant.conf`:
```ini
network={
    ssid="Medifocal 5GHz"
    psk="demur52596uf"
}
```

Then restart:
```bash
sudo wpa_cli -i wlan0 reconfigure
```

### 4. Run Server

```bash
sudo python3 /home/pi/autoclave_sync_server.py
```

### 5. Run as Service (Optional)

Create `/etc/systemd/system/autoclave-sync-server.service`:
```ini
[Unit]
Description=Autoclave USB Sync Server
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/pi/autoclave_sync_server.py
Restart=always
RestartSec=10
User=root

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable autoclave-sync-server.service
sudo systemctl start autoclave-sync-server.service
```

## API Endpoints

### 1. Status Endpoint

**GET** `http://<raspberry-pi-ip>:8080/status`

Returns current status:
```json
{
  "status": "online",
  "wifi_connected": true,
  "ip_address": "192.168.1.100",
  "sync_in_progress": false,
  "last_sync_time": 1701234567.89,
  "last_sync_status": {
    "status": "success",
    "message": "Sync complete: 3 file(s) uploaded",
    "files_uploaded": 3,
    "duration_seconds": 12.34
  }
}
```

### 2. Trigger Sync

**GET** `http://<raspberry-pi-ip>:8080/trigger`

Triggers a sync cycle immediately:
```json
{
  "status": "triggered",
  "message": "Sync cycle started"
}
```

**Alternative:** `http://<raspberry-pi-ip>:8080/sync` (same as /trigger)

## Usage Examples

### From Browser

1. Open browser on any device on same network
2. Navigate to: `http://<raspberry-pi-ip>:8080/status`
3. To trigger sync: `http://<raspberry-pi-ip>:8080/trigger`

### From Command Line (curl)

**Check Status:**
```bash
curl http://192.168.1.100:8080/status
```

**Trigger Sync:**
```bash
curl http://192.168.1.100:8080/trigger
```

### From Python

```python
import requests

# Check status
response = requests.get("http://192.168.1.100:8080/status")
print(response.json())

# Trigger sync
response = requests.get("http://192.168.1.100:8080/trigger")
print(response.json())
```

### From JavaScript/Web App

```javascript
// Check status
fetch('http://192.168.1.100:8080/status')
  .then(response => response.json())
  .then(data => console.log(data));

// Trigger sync
fetch('http://192.168.1.100:8080/trigger')
  .then(response => response.json())
  .then(data => console.log(data));
```

## Finding Raspberry Pi IP Address

**On Raspberry Pi:**
```bash
hostname -I
```

**From another device on network:**
```bash
# Linux/Mac
arp -a | grep raspberry

# Or scan network
nmap -sn 192.168.1.0/24 | grep -B 2 Raspberry
```

**Or check router admin panel** for connected devices.

## How It Works

1. **Server Starts**: Connects to WiFi and starts web server on port 8080
2. **Automatic Sync**: Still runs at midnight via scheduler
3. **Manual Trigger**: Send HTTP request to `/trigger` endpoint
4. **Background Processing**: Sync runs in background thread
5. **Status Updates**: Check `/status` for current state

## Troubleshooting

### WiFi Won't Connect

**Check if 5GHz is supported:**
```bash
iw list | grep -A 10 "Band 2"
```

If no output, device doesn't support 5GHz. Use 2.4GHz network instead.

**Check WiFi status:**
```bash
iwgetid -r  # Show connected network
ip addr show wlan0  # Show WiFi interface
```

### Server Won't Start

**Check if port is in use:**
```bash
sudo netstat -tulpn | grep 8080
```

**Check firewall:**
```bash
sudo ufw allow 8080
```

### Can't Access from Other Devices

1. Check Raspberry Pi IP address
2. Ensure devices are on same network
3. Check firewall rules
4. Try accessing from Raspberry Pi itself: `curl http://localhost:8080/status`

## Security Notes

⚠️ **Current implementation has no authentication** - anyone on the network can trigger syncs.

For production, consider:
- Adding authentication (API key, basic auth)
- Using HTTPS
- Restricting access by IP
- Adding rate limiting

## Default Configuration

- **Port**: 8080
- **Host**: 0.0.0.0 (listens on all interfaces)
- **WiFi SSID**: Medifocal 5GHz
- **WiFi Password**: demur52596uf

To change, edit `autoclave_sync_server.py`:
```python
WIFI_SSID = "YourNetwork"
WIFI_PASSWORD = "YourPassword"
SERVER_PORT = 8080
```






