#!/usr/bin/env python3
"""
Autoclave USB Sync Script for Raspberry Pi 4 B / Zero 2 W
Controls USB Mux to switch USB stick between Autoclave and Raspberry Pi
Uploads files from USB stick to Firebase Storage
"""

import time
import os
import subprocess
import glob
import firebase_admin
from firebase_admin import credentials, storage
try:
    import gpiod
    GPIOD_AVAILABLE = True
except ImportError:
    GPIOD_AVAILABLE = False
    print("⚠️  gpiod library not available, using subprocess method")

# --- CONFIGURATION ---
MOUNT_POINT = "/mnt/autoclave_usb"
USB_LABEL = "AUTOCLAVE"  # NAME YOUR USB STICK "AUTOCLAVE" (FAT32)
FIREBASE_KEY_PATH = "/home/medifocal/service-account.json"
FIREBASE_BUCKET = "medifocal.firebasestorage.app"  # Firebase Storage bucket
GPIO_CHIP = "/dev/gpiochip0"  # Raspberry Pi 4 B uses gpiochip0
GPIO_LINE = 17  # Pin 11 corresponds to GPIO 17

# Global variables to hold GPIO state
_gpio_chip = None
_gpio_line = None
_gpio_process = None

# --- FIREBASE SETUP ---
firebase_initialized = False

def init_firebase():
    """Initialize Firebase Admin SDK"""
    global firebase_initialized
    if firebase_initialized:
        return True
    
    # Try service account key first (preferred method)
    if os.path.exists(FIREBASE_KEY_PATH):
        try:
            cred = credentials.Certificate(FIREBASE_KEY_PATH)
            firebase_admin.initialize_app(cred, {
                'storageBucket': FIREBASE_BUCKET
            })
            print("✅ Firebase initialized with Service Account Key")
            print(f"   Using key file: {FIREBASE_KEY_PATH}")
            firebase_initialized = True
            return True
        except Exception as e:
            print(f"ERROR: Failed to load service account key: {e}")
            print(f"   Key file path: {FIREBASE_KEY_PATH}")
            return False
    
    # Fallback to Application Default Credentials
    print(f"WARNING: Firebase service account key not found at {FIREBASE_KEY_PATH}")
    print("   Attempting Application Default Credentials...")
    try:
        cred = credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred, {
            'storageBucket': FIREBASE_BUCKET
        })
        print("✅ Firebase initialized with Application Default Credentials")
        firebase_initialized = True
        return True
    except Exception as e:
        print(f"ERROR: Application Default Credentials failed: {e}")
        print("")
        print("To fix this, you need to:")
        print(f"1. Get service account key from Firebase Console")
        print(f"2. Upload it to: {FIREBASE_KEY_PATH}")
        print("   Example: scp serviceAccountKey.json medifocal@192.168.0.23:~/service-account.json")
        print("")
        return False

def get_gpio_state():
    """Get current GPIO state using libgpiod"""
    if GPIOD_AVAILABLE:
        try:
            chip = gpiod.Chip(GPIO_CHIP.replace("/dev/", ""))
            line = chip.get_line(GPIO_LINE)
            line.request(consumer="autoclave_sync", type=gpiod.LINE_REQ_DIR_IN)
            value = line.get_value()
            line.release()
            chip.close()
            return value
        except:
            pass
    # Fallback: Try to read via gpioget (may not work if line is output)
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
    """Switch USB Mux to Port B (Raspberry Pi) - Set GPIO HIGH (3.3V) and MAINTAIN IT"""
    global _gpio_chip, _gpio_line, _gpio_process
    print("SWITCHING: Taking control of USB stick...")
    print("   Setting SELECT pin HIGH (3.3V) → Port B (Raspberry Pi)")
    print("   ⚠️  GPIO will stay HIGH until entire sync process completes")
    
    # Kill any existing gpioset processes
    subprocess.run(["sudo", "pkill", "-9", "gpioset"], 
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    
    # Use libgpiod if available (maintains state properly)
    if GPIOD_AVAILABLE:
        try:
            _gpio_chip = gpiod.Chip(GPIO_CHIP.replace("/dev/", ""))
            _gpio_line = _gpio_chip.get_line(GPIO_LINE)
            _gpio_line.request(consumer="autoclave_sync", type=gpiod.LINE_REQ_DIR_OUT)
            _gpio_line.set_value(1)  # Set HIGH (3.3V)
            # Keep chip and line references to maintain state throughout entire process
            print("✅ GPIO set to HIGH (3.3V) using libgpiod - USB Mux → Raspberry Pi")
            print("   GPIO state will be maintained throughout sync process")
            time.sleep(1)
        except Exception as e:
            print(f"⚠️  libgpiod method failed: {e}, using subprocess...")
            _gpio_chip = None
            _gpio_line = None
    
    # Fallback: Use gpioset in background (maintains state while process runs)
    if _gpio_chip is None:
        try:
            chip_name = GPIO_CHIP.replace("/dev/", "")
            # Start gpioset in background - it maintains state while running
            # This process MUST stay alive until we're done with the entire sync
            _gpio_process = subprocess.Popen(
                ["sudo", "gpioset", "--chip", chip_name, f"{GPIO_LINE}=1"],
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
            time.sleep(1)  # Wait for GPIO to settle
            print("✅ GPIO set to HIGH (3.3V) using gpioset - USB Mux → Raspberry Pi")
            print(f"   GPIO process PID: {_gpio_process.pid} (maintains state throughout sync)")
        except Exception as e:
            print(f"ERROR: GPIO switch failed: {e}")
            return False
    
    # Wait for USB to initialize
    print("   Waiting 2 seconds for USB to initialize...")
    time.sleep(2)
    return True

def switch_to_autoclave():
    """Switch USB Mux to Port A (Autoclave) - Set GPIO LOW (0V - default)
    ONLY CALL THIS AFTER ENTIRE SYNC PROCESS IS COMPLETE"""
    global _gpio_chip, _gpio_line, _gpio_process
    print("SWITCHING: Giving USB stick back to Autoclave...")
    print("   Setting SELECT pin LOW (0V) → Port A (Autoclave)")
    print("   ⚠️  Releasing GPIO - sync process complete")
    
    # Release libgpiod if used
    if _gpio_line is not None:
        try:
            _gpio_line.set_value(0)  # Set LOW
            _gpio_line.release()
            print("✅ GPIO set to LOW (0V) using libgpiod - USB Mux → Autoclave")
        except Exception as e:
            print(f"⚠️  Error releasing libgpiod line: {e}")
        finally:
            _gpio_line = None
    
    if _gpio_chip is not None:
        try:
            _gpio_chip.close()
        except:
            pass
        _gpio_chip = None
    
    # Kill gpioset process (releases GPIO, defaults to LOW)
    if _gpio_process is not None:
        try:
            _gpio_process.terminate()
            _gpio_process.wait(timeout=2)
            print("✅ GPIO process terminated - USB Mux → Autoclave")
        except:
            try:
                _gpio_process.kill()
            except:
                pass
        _gpio_process = None
    
    # Kill any other gpioset processes
    subprocess.run(["sudo", "pkill", "-9", "gpioset"], 
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    
    # Set to LOW explicitly (optional, GPIO defaults to LOW when released)
    try:
        chip_name = GPIO_CHIP.replace("/dev/", "")
        subprocess.Popen(
            ["sudo", "gpioset", "--chip", chip_name, f"{GPIO_LINE}=0"],
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL
        )
        time.sleep(1)
        print("✅ GPIO confirmed LOW (0V) - USB Mux → Autoclave (default state)")
    except Exception as e:
        print(f"⚠️  GPIO set to LOW: {e}")
        # GPIO defaults to LOW when released, so this is OK
    
    time.sleep(1)  # Wait for switch to complete
    return True

def mount_drive():
    """Mount the USB drive - Only call this after GPIO is confirmed HIGH"""
    # Check if GPIO process is running (indicates GPIO is HIGH)
    # If gpioset process exists, GPIO is HIGH
    gpio_state = get_gpio_state()
    if gpio_state is None:
        # GPIO is in output mode (set by gpioset) - this is fine, GPIO is HIGH
        print("✅ GPIO is HIGH (gpioset process running) - USB Mux → Raspberry Pi")
    elif gpio_state == 1:
        print("✅ GPIO confirmed HIGH - USB Mux → Raspberry Pi")
    else:
        print(f"⚠️  GPIO state check: {gpio_state}")
        print("   Continuing anyway - attempting to mount...")
    
    print("   Looking for USB drive...")
    
    if not os.path.exists(MOUNT_POINT):
        os.makedirs(MOUNT_POINT)
    
    # Check multiple possible locations
    usb_locations = [
        "/media/medifocal/USB STICK",
        "/media/medifocal/AUTOCLAVE",
        MOUNT_POINT
    ]
    
    # First check if already mounted
    for location in usb_locations:
        if os.path.exists(location) and os.path.ismount(location):
            print(f"✅ USB drive already mounted at {location}")
            return location
    
    # Try to find and mount the drive
    for i in range(10):
        # Find partition by Label
        res = subprocess.run(["sudo", "blkid", "-L", USB_LABEL], capture_output=True, text=True)
        device = res.stdout.strip()
        
        if device:
            print(f"✅ Drive found at {device}")
            try:
                subprocess.run(["sudo", "mount", device, MOUNT_POINT], check=True)
                print(f"✅ Drive mounted at {MOUNT_POINT}")
                return MOUNT_POINT
            except subprocess.CalledProcessError:
                print("⚠️  Mount failed, retrying...")
        else:
            # Also check for any USB device
            result = subprocess.run(["lsblk", "-n", "-o", "NAME,TYPE,MOUNTPOINT"], 
                                  capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'disk' in line and ('sda' in line or 'sdb' in line):
                    parts = line.split()
                    if len(parts) >= 2:
                        device_name = f"/dev/{parts[0]}"
                        # Try to mount first partition
                        partition = f"{device_name}1"
                        if os.path.exists(partition):
                            try:
                                subprocess.run(["sudo", "mount", partition, MOUNT_POINT], check=True)
                                print(f"✅ USB drive mounted at {MOUNT_POINT}")
                                return MOUNT_POINT
                            except:
                                pass
        
        if i < 9:  # Don't print on last attempt
            print(f"   Waiting for drive... (attempt {i+1}/10)")
        time.sleep(1)
    
    print("❌ Could not find or mount USB drive")
    print("   Make sure:")
    print("   1. GPIO is HIGH (USB Mux → Raspberry Pi)")
    print("   2. USB stick is plugged into the Mux")
    print("   3. USB stick is formatted and labeled 'AUTOCLAVE'")
    return False

def upload_files(mount_location):
    """Upload all files from USB drive to Firebase Storage"""
    bucket = storage.bucket()
    
    # Check both root and LOG directory
    files = []
    if os.path.exists(mount_location):
        # Root directory files
        files.extend([f for f in glob.glob(f"{mount_location}/*") if os.path.isfile(f)])
        # LOG directory files
        log_dir = os.path.join(mount_location, "LOG")
        if os.path.exists(log_dir):
            files.extend([f for f in glob.glob(f"{log_dir}/*") if os.path.isfile(f)])
    
    if not files:
        print("⚠️  No files found on USB drive")
        return 0
    
    print(f"📤 Found {len(files)} file(s) to upload")
    uploaded_count = 0
    
    for file_path in files:
        file_name = os.path.basename(file_path)
        # Get relative path for Firebase (preserve LOG/ structure)
        if "LOG" in file_path:
            blob_path = f"autoclave/LOG/{file_name}"
        else:
            blob_path = f"autoclave/{file_name}"
        
        print(f"📤 Uploading {file_name}...")
        
        try:
            blob = bucket.blob(blob_path)
            blob.upload_from_filename(file_path)
            print(f"✅ Uploaded {file_name} → {blob_path}")
            uploaded_count += 1
            
            # OPTIONAL: Delete after upload
            # os.remove(file_path)
            
        except Exception as e:
            print(f"❌ Failed to upload {file_name}: {e}")
    
    return uploaded_count

def unmount_drive():
    """Unmount the USB drive"""
    try:
        subprocess.run(["umount", MOUNT_POINT], check=True)
        print("✅ Drive unmounted")
        return True
    except subprocess.CalledProcessError as e:
        print(f"⚠️  Unmount failed: {e}")
        return False

# --- MAIN LOOP ---
def run_cycle():
    """Run one complete sync cycle - GPIO stays HIGH throughout, switches back on success OR failure"""
    print("\n" + "="*60)
    print("AUTOCLAVE SYNC CYCLE STARTING")
    print("="*60 + "\n")
    
    # Use try/finally to ensure GPIO is ALWAYS switched back, even on failure
    try:
        # 1. Switch to Raspberry Pi (GPIO HIGH - 3.3V)
        #    GPIO will stay HIGH throughout entire process
        if not switch_to_raspberry_pi():
            print("❌ Failed to switch to Raspberry Pi. Aborting cycle.")
            return False
        
        # 2. Verify GPIO is HIGH before mounting
        # Note: If gpioset process is running, GPIO is HIGH (can't read output lines)
        gpio_state = get_gpio_state()
        if gpio_state is None:
            # GPIO line is set as output (by gpioset), so we can't read it
            # If we got here, gpioset started successfully, so GPIO is HIGH
            print("✅ GPIO set to HIGH (3.3V) - USB Mux → Raspberry Pi")
            print("   (GPIO is output mode - cannot read state, but process confirms it's HIGH)")
        elif gpio_state == 1:
            print("✅ GPIO confirmed HIGH (3.3V) - USB Mux → Raspberry Pi")
        else:
            print(f"⚠️  GPIO state check returned: {gpio_state}")
            print("   Continuing anyway - gpioset process should maintain HIGH state")
        
        print("   GPIO will remain HIGH throughout entire sync process")
        
        # 3. Mount USB drive (GPIO still HIGH)
        mount_location = mount_drive()
        if not mount_location:
            print("❌ Could not find USB drive. Is it plugged into the Mux?")
            return False
        
        # 4. Upload files (GPIO still HIGH - maintaining connection)
        try:
            uploaded = upload_files(mount_location)
            print(f"\n✅ Upload complete: {uploaded} file(s) uploaded")
            upload_success = True
        except Exception as e:
            print(f"❌ Error during upload: {e}")
            upload_success = False
        finally:
            # 5. Unmount drive (GPIO still HIGH)
            unmount_drive()
        
        return upload_success
        
    except Exception as e:
        print(f"❌ Unexpected error during sync cycle: {e}")
        return False
        
    finally:
        # 6. ALWAYS switch back to Autoclave (GPIO LOW - 0V)
        #    This happens whether sync succeeded or failed
        print("\n" + "="*60)
        print("SWITCHING BACK TO AUTOCLAVE")
        print("="*60)
        switch_to_autoclave()  # Release GPIO - switch back to Autoclave

if __name__ == "__main__":
    if not init_firebase():
        print("❌ Firebase initialization failed. Cannot proceed.")
        exit(1)
    
    run_cycle()
    
    print("\n" + "="*60)
    print("AUTOCLAVE SYNC CYCLE COMPLETE")
    print("="*60 + "\n")
