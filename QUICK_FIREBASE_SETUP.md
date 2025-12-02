# Quick Firebase Hosting & Remote Control Setup

## 🚀 Quick Start

### 1. Install Firebase CLI
```bash
npm install -g firebase-tools
firebase login
```

### 2. Initialize & Deploy
```bash
cd ~/medifocal\ autoclave
firebase init
# Select: Hosting, Firestore
# Project: medifocal
# Public: public
# SPA: Yes

firebase deploy
```

### 3. Get Web Config
1. Firebase Console → Project Settings → General
2. Scroll to "Your apps" → Web app → Config
3. Copy the config object
4. Edit `public/index.html` and replace the `firebaseConfig` object

### 4. Setup Remote Control on Pi
```bash
# On Raspberry Pi
cd ~/medifocal-autoclave

# Run remote control service
sudo python3 scripts/autoclave_sync_remote.py
```

Or setup as systemd service (see README_FIREBASE_SETUP.md)

## 📱 Access Web Interface

After deployment, visit:
- `https://medifocal.web.app` (or your custom domain)

## 🎯 How Remote Control Works

1. **Web Interface** → Sends command to Firestore
2. **Raspberry Pi** → Checks Firestore every 10 seconds
3. **Pi executes** → Runs sync cycle
4. **Pi reports back** → Updates status in Firestore
5. **Web Interface** → Shows real-time status

## ✅ Benefits

- Works from **any WiFi network**
- **No port forwarding** needed
- **Real-time monitoring**
- **Secure** via Firebase





