# Firebase Deployment Instructions

## Firebase CLI Installation

Since we can't install globally, use one of these methods:

### Option 1: Install Locally (Recommended)
```bash
cd ~/medifocal\ autoclave
npm install firebase-tools
npx firebase login
npx firebase init
npx firebase deploy
```

### Option 2: Use Docker
```bash
docker run -it --rm -v $(pwd):/workspace -w /workspace node:18 npx firebase-tools login
docker run -it --rm -v $(pwd):/workspace -w /workspace node:18 npx firebase-tools deploy
```

### Option 3: Manual Deployment via Console
1. Go to Firebase Console → Hosting
2. Click "Get started"
3. Follow the manual upload instructions

## After Deployment

1. **Get Firebase Web Config:**
   - Go to: https://console.firebase.google.com/project/medifocal/settings/general
   - Scroll to "Your apps" → Web app
   - Copy the `firebaseConfig` object
   - Update `public/index.html` line 75-82 with your config

2. **Redeploy:**
   ```bash
   npx firebase deploy --only hosting
   ```

3. **Access Web Interface:**
   - Visit: https://medifocal.web.app
   - Or your custom domain if configured

## Remote Control Service

The service is already installed on the Raspberry Pi:
- **Service:** `autoclave-remote.service`
- **Status:** `sudo systemctl status autoclave-remote`
- **Logs:** `sudo journalctl -u autoclave-remote -f`
- **Restart:** `sudo systemctl restart autoclave-remote`

The service will:
- Connect to Firebase Firestore
- Check for commands every 10 seconds
- Execute sync when command received
- Report status back to Firestore





