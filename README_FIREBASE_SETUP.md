# Firebase Hosting & Remote Control Setup

## Overview

This setup allows you to:
1. **Host the project** on Firebase Hosting
2. **Control the Raspberry Pi remotely** from anywhere, even on different WiFi networks
3. **Monitor sync status** in real-time

## Setup Instructions

### 1. Install Firebase CLI

```bash
npm install -g firebase-tools
firebase login
```

### 2. Initialize Firebase in Project

```bash
cd ~/medifocal\ autoclave
firebase init
```

Select:
- ✅ Hosting
- ✅ Firestore
- Use existing project: `medifocal`
- Public directory: `public`
- Single-page app: Yes

### 3. Deploy Firebase Hosting

```bash
firebase deploy --only hosting
```

### 4. Deploy Firestore Rules

```bash
firebase deploy --only firestore:rules
```

### 5. Get Firebase Web Config

1. Go to Firebase Console → Project Settings → General
2. Scroll to "Your apps" → Web app
3. Copy the `firebaseConfig` object
4. Update `public/index.html` with your config:

```javascript
const firebaseConfig = {
    apiKey: "YOUR_API_KEY",
    authDomain: "medifocal.firebaseapp.com",
    projectId: "medifocal",
    storageBucket: "medifocal.firebasestorage.app",
    messagingSenderId: "YOUR_SENDER_ID",
    appId: "YOUR_APP_ID"
};
```

### 6. Setup Remote Control on Raspberry Pi

```bash
# On Raspberry Pi
cd ~/medifocal-autoclave

# Copy the remote control script
scp scripts/autoclave_sync_remote.py medifocal@192.168.0.23:~/medifocal-autoclave/

# Install as a service (optional)
sudo nano /etc/systemd/system/autoclave-remote.service
```

Service file content:
```ini
[Unit]
Description=Autoclave Remote Control Service
After=network.target

[Service]
Type=simple
User=medifocal
WorkingDirectory=/home/medifocal/medifocal-autoclave
ExecStart=/usr/bin/python3 /home/medifocal/medifocal-autoclave/autoclave_sync_remote.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable autoclave-remote.service
sudo systemctl start autoclave-remote.service
sudo systemctl status autoclave-remote.service
```

## Usage

### Web Interface

1. Visit: `https://medifocal.web.app` (or your Firebase hosting URL)
2. Click "Trigger Sync Now" to remotely start a sync
3. View real-time status and sync history

### How It Works

1. **Web Interface** → Writes command to Firestore `commands` collection
2. **Raspberry Pi** → Polls Firestore every 10 seconds for pending commands
3. **Pi executes command** → Runs sync cycle
4. **Pi updates status** → Writes results to Firestore `status` collection
5. **Web Interface** → Displays updated status

### Benefits

- ✅ **Works from anywhere** - Pi connects to Firebase, not your local network
- ✅ **Real-time monitoring** - See Pi status and sync history
- ✅ **Remote control** - Trigger syncs from web interface
- ✅ **No port forwarding** - Uses Firebase as intermediary
- ✅ **Secure** - Firebase handles authentication

## Files

- `public/index.html` - Web control interface
- `scripts/autoclave_sync_remote.py` - Remote control service
- `firebase.json` - Firebase configuration
- `firestore.rules` - Security rules

## Troubleshooting

### Pi not showing as online
- Check if `autoclave_sync_remote.py` is running
- Check Firestore rules allow read/write
- Verify service account key is correct

### Commands not executing
- Check Pi logs: `sudo journalctl -u autoclave-remote -f`
- Verify Firestore connection
- Check command status in Firestore console





