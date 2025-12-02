#!/usr/bin/env python3
"""
Autoclave USB Sync Server for Raspberry Pi 4 B / Zero 2 W
- Connects to WiFi (5GHz or 2.4GHz)
- Runs sync at midnight automatically
- Provides web API for manual trigger
"""

import time
import os
import subprocess
import glob
import firebase_admin
from firebase_admin import credentials, storage
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import threading
try:
    import schedule
except ImportError:
    print("⚠️  'schedule' library not installed. Install with: pip3 install schedule")
    schedule = None

# --- CONFIGURATION ---
MOUNT_POINT = "/mnt/autoclave_usb"
USB_LABEL = "AUTOCLAVE"
FIREBASE_KEY_PATH = "/home/medifocal/service-account.json"
FIREBASE_BUCKET = "medifocal.firebasestorage.app"
GPIO_CHIP = "/dev/gpiochip0"
GPIO_LINE = 17

# WiFi Configuration
WIFI_SSID = "Medifocal 5GHz"
WIFI_PASSWORD = "demur52596uf"

# Server Configuration
SERVER_PORT = 8080
SERVER_HOST = "0.0.0.0"  # Listen on all interfaces

# State
sync_in_progress = False
last_sync_time = None
last_sync_status = None

# Firebase initialization
firebase_initialized = False

def init_firebase():
    """Initialize Firebase Admin SDK"""
    global firebase_initialized
    if firebase_initialized:
        return True
    
    try:
        # Try with service account key if it exists
        if os.path.exists(FIREBASE_KEY_PATH):
            cred = credentials.Certificate(FIREBASE_KEY_PATH)
            firebase_admin.initialize_app(cred, {
                'storageBucket': FIREBASE_BUCKET
            })
            print("✅ Firebase initialized with service account key")
        else:
            # Try Application Default Credentials (checks environment variables, metadata service, etc.)
            try:
                firebase_admin.initialize_app({
                    'storageBucket': FIREBASE_BUCKET
                })
                print("✅ Firebase initialized with Application Default Credentials")
            except ValueError:
                cred = credentials.ApplicationDefault()
                firebase_admin.initialize_app(cred, {
                    'storageBucket': FIREBASE_BUCKET
                })
                print("✅ Firebase initialized with Application Default Credentials")
        firebase_initialized = True
        return True
    except Exception as e:
        print(f"ERROR: Firebase initialization failed: {e}")
        print("   Note: Firebase Admin SDK requires credentials")
        print("   Admin SDK bypasses Security Rules - it's designed for server-side admin access")
        return False

def connect_to_wifi():
    """Connect to WiFi network"""
    print(f"Connecting to WiFi: {WIFI_SSID}...")
    
    # Check if already connected
    result = subprocess.run(["iwgetid", "-r"], capture_output=True, text=True)
    if result.returncode == 0 and WIFI_SSID in result.stdout:
        print(f"✅ Already connected to {WIFI_SSID}")
        return True
    
    # Use wpa_supplicant or nmcli to connect
    # Try nmcli first (if NetworkManager is available)
    try:
        result = subprocess.run([
            "nmcli", "device", "wifi", "connect", WIFI_SSID, "password", WIFI_PASSWORD
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print(f"✅ Connected to {WIFI_SSID}")
            time.sleep(3)  # Wait for IP assignment
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    # Fallback: Use wpa_supplicant method
    print("⚠️  NetworkManager not available, trying wpa_supplicant method...")
    print("   You may need to configure WiFi manually via raspi-config or wpa_supplicant.conf")
    
    return False

def get_ip_address():
    """Get Raspberry Pi IP address"""
    try:
        result = subprocess.run(["hostname", "-I"], capture_output=True, text=True)
        ip = result.stdout.strip().split()[0]
        return ip
    except:
        return "unknown"

def get_gpio_state():
    """Get current GPIO state"""
    try:
        chip_name = GPIO_CHIP.replace("/dev/", "")
        result = subprocess.run(["sudo", "gpioget", "--chip", chip_name, str(GPIO_LINE)], 
                              capture_output=True, text=True, timeout=2)
        if result.returncode == 0:
            state = result.stdout.strip()
            return int(state) if state.isdigit() else None
    except:
        pass
    return None

def switch_to_raspberry_pi():
    """Switch USB Mux to Port B (Raspberry Pi) - Set GPIO HIGH"""
    # Check current state
    current_state = get_gpio_state()
    if current_state == 1:
        print("✅ GPIO already HIGH (already connected to Raspberry Pi)")
        return True
    
    try:
        chip_name = GPIO_CHIP.replace("/dev/", "")
        # Kill any existing gpioset processes
        subprocess.run(["sudo", "pkill", "-9", "gpioset"], 
                      capture_output=True, stderr=subprocess.DEVNULL)
        time.sleep(0.5)
        
        subprocess.run(["sudo", "gpioset", "--chip", chip_name, f"{GPIO_LINE}=1"], 
                      check=True, timeout=5)
        time.sleep(0.5)
        
        # Verify it's HIGH
        new_state = get_gpio_state()
        if new_state != 1:
            print(f"ERROR: GPIO state is {new_state}, expected 1 (HIGH)")
            return False
        
        time.sleep(2)  # Wait for USB to initialize
        return True
    except Exception as e:
        print(f"ERROR: Failed to switch to Raspberry Pi: {e}")
        return False

def switch_to_autoclave():
    """Switch USB Mux to Port A (Autoclave) - Set GPIO LOW (default)"""
    # Check current state
    current_state = get_gpio_state()
    if current_state == 0:
        return True  # Already LOW
    
    try:
        chip_name = GPIO_CHIP.replace("/dev/", "")
        # Kill any existing gpioset processes
        subprocess.run(["sudo", "pkill", "-9", "gpioset"], 
                      capture_output=True, stderr=subprocess.DEVNULL)
        time.sleep(0.5)
        
        subprocess.run(["sudo", "gpioset", "--chip", chip_name, f"{GPIO_LINE}=0"], 
                      check=True, timeout=5)
        time.sleep(0.5)
        
        # Verify it's LOW
        new_state = get_gpio_state()
        if new_state != 0:
            print(f"ERROR: GPIO state is {new_state}, expected 0 (LOW)")
            return False
        
        time.sleep(1)
        return True
    except Exception as e:
        print(f"ERROR: Failed to switch to Autoclave: {e}")
        return False

def mount_drive():
    """Mount the USB drive - Only call this after GPIO is confirmed HIGH"""
    # First verify GPIO is HIGH
    gpio_state = get_gpio_state()
    if gpio_state != 1:
        print(f"⚠️  GPIO is not HIGH (state: {gpio_state}). USB Mux not switched to Raspberry Pi.")
        return False
    
    # Check multiple possible locations
    usb_locations = [
        "/media/medifocal/USB STICK",
        "/media/medifocal/AUTOCLAVE",
        MOUNT_POINT
    ]
    
    # First check if already mounted
    for location in usb_locations:
        if os.path.exists(location) and os.path.ismount(location):
            return location
    
    if not os.path.exists(MOUNT_POINT):
        os.makedirs(MOUNT_POINT)
    
    for i in range(10):
        res = subprocess.run(["sudo", "blkid", "-L", USB_LABEL], capture_output=True, text=True, timeout=5)
        device = res.stdout.strip()
        
        if device:
            try:
                subprocess.run(["sudo", "mount", device, MOUNT_POINT], check=True, timeout=5)
                return MOUNT_POINT
            except:
                pass
        time.sleep(1)
    
    return False

def upload_files(mount_location):
    """Upload all files from USB drive to Firebase Storage"""
    bucket = storage.bucket()
    
    # Check both root and LOG directory
    files = []
    if os.path.exists(mount_location):
        files.extend([f for f in glob.glob(f"{mount_location}/*") if os.path.isfile(f)])
        log_dir = os.path.join(mount_location, "LOG")
        if os.path.exists(log_dir):
            files.extend([f for f in glob.glob(f"{log_dir}/*") if os.path.isfile(f)])
    
    if not files:
        return 0
    
    uploaded_count = 0
    for file_path in files:
        file_name = os.path.basename(file_path)
        # Get relative path for Firebase (preserve LOG/ structure)
        if "LOG" in file_path:
            blob_path = f"autoclave/LOG/{file_name}"
        else:
            blob_path = f"autoclave/{file_name}"
        
        try:
            blob = bucket.blob(blob_path)
            blob.upload_from_filename(file_path)
            uploaded_count += 1
        except Exception as e:
            print(f"❌ Failed to upload {file_name}: {e}")
    
    return uploaded_count

def unmount_drive():
    """Unmount the USB drive"""
    try:
        subprocess.run(["umount", MOUNT_POINT], check=True, timeout=5)
        return True
    except:
        return False

def run_sync_cycle():
    """Run one complete sync cycle"""
    global sync_in_progress, last_sync_time, last_sync_status
    
    if sync_in_progress:
        return {"status": "error", "message": "Sync already in progress"}
    
    sync_in_progress = True
    start_time = time.time()
    
    try:
        print("\n" + "="*60)
        print("SYNC CYCLE STARTING")
        print("="*60 + "\n")
        
        # Switch to Raspberry Pi
        if not switch_to_raspberry_pi():
            last_sync_status = {"status": "error", "message": "Failed to switch to Raspberry Pi"}
            return last_sync_status
        
        # Verify GPIO is HIGH before mounting
        gpio_state = get_gpio_state()
        if gpio_state != 1:
            switch_to_autoclave()
            last_sync_status = {"status": "error", "message": f"GPIO not HIGH (state: {gpio_state})"}
            return last_sync_status
        
        # Mount drive
        mount_location = mount_drive()
        if not mount_location:
            switch_to_autoclave()
            last_sync_status = {"status": "error", "message": "Failed to mount USB drive"}
            return last_sync_status
        
        # Upload files
        uploaded = upload_files(mount_location)
        
        # Unmount and switch back
        unmount_drive()
        switch_to_autoclave()
        
        duration = time.time() - start_time
        last_sync_time = time.time()
        last_sync_status = {
            "status": "success",
            "message": f"Sync complete: {uploaded} file(s) uploaded",
            "files_uploaded": uploaded,
            "duration_seconds": round(duration, 2)
        }
        
        print(f"\n✅ Sync complete: {uploaded} file(s) uploaded in {duration:.2f}s")
        print("="*60 + "\n")
        
        return last_sync_status
        
    except Exception as e:
        last_sync_status = {"status": "error", "message": str(e)}
        switch_to_autoclave()
        return last_sync_status
    finally:
        sync_in_progress = False

class SyncRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for sync API"""
    
    def do_GET(self):
        """Handle GET requests"""
        if self.path == "/" or self.path == "/status":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            
            status = {
                "status": "online",
                "wifi_connected": bool(subprocess.run(["iwgetid", "-r"], capture_output=True).returncode == 0),
                "ip_address": get_ip_address(),
                "sync_in_progress": sync_in_progress,
                "last_sync_time": last_sync_time,
                "last_sync_status": last_sync_status
            }
            
            self.wfile.write(json.dumps(status, indent=2).encode())
            
        elif self.path == "/trigger" or self.path == "/sync":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            
            # Run sync in background thread
            def sync_thread():
                result = run_sync_cycle()
                print(f"Sync result: {result}")
            
            thread = threading.Thread(target=sync_thread)
            thread.start()
            
            response = {
                "status": "triggered",
                "message": "Sync cycle started"
            }
            self.wfile.write(json.dumps(response, indent=2).encode())
            
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        pass

def start_web_server():
    """Start the web server"""
    server = HTTPServer((SERVER_HOST, SERVER_PORT), SyncRequestHandler)
    print(f"🌐 Web server started on http://{get_ip_address()}:{SERVER_PORT}")
    print(f"   Status: http://{get_ip_address()}:{SERVER_PORT}/status")
    print(f"   Trigger: http://{get_ip_address()}:{SERVER_PORT}/trigger")
    server.serve_forever()

def scheduled_sync():
    """Scheduled sync function (runs at midnight)"""
    print("\n⏰ Scheduled sync triggered (midnight)")
    run_sync_cycle()

def main():
    """Main function"""
    print("="*60)
    print("AUTOCLAVE USB SYNC SERVER")
    print("="*60)
    print(f"WiFi SSID: {WIFI_SSID}")
    print(f"Server Port: {SERVER_PORT}")
    print("="*60 + "\n")
    
    # Initialize Firebase
    if not init_firebase():
        print("❌ Cannot proceed without Firebase. Exiting.")
        exit(1)
    
    # Connect to WiFi
    connect_to_wifi()
    time.sleep(2)
    
    # Get IP address
    ip = get_ip_address()
    print(f"📡 IP Address: {ip}\n")
    
    # Schedule midnight sync
    if schedule:
        schedule.every().day.at("00:00").do(scheduled_sync)
        print("✅ Scheduled sync: Every day at midnight (00:00)\n")
        
        # Start scheduler in background thread
        def scheduler_thread():
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        
        scheduler = threading.Thread(target=scheduler_thread, daemon=True)
        scheduler.start()
    else:
        print("⚠️  Schedule library not available. Using cron for midnight sync instead.\n")
    
    # Start web server (blocking)
    try:
        start_web_server()
    except KeyboardInterrupt:
        print("\n🛑 Stopping server...")
        switch_to_autoclave()
        print("✅ Server stopped")

if __name__ == "__main__":
    main()

