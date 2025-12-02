#!/usr/bin/env python3
"""
Autoclave Sync Script with Firebase Remote Control
Listens for remote commands from Firebase Firestore
Works from any WiFi network - connects to Firebase
"""

import time
import os
import subprocess
import glob
import firebase_admin
from firebase_admin import credentials, storage, firestore
try:
    import gpiod
    GPIOD_AVAILABLE = True
except ImportError:
    GPIOD_AVAILABLE = False

# Import the main sync functions
# Note: This script should be in the same directory as autoclave_sync.py
import sys
import importlib.util

# Load autoclave_sync module - go up one directory from scripts/
script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
sync_script_path = os.path.join(parent_dir, 'autoclave_sync.py')

if not os.path.exists(sync_script_path):
    # Try same directory
    sync_script_path = os.path.join(script_dir, 'autoclave_sync.py')

spec = importlib.util.spec_from_file_location("autoclave_sync", sync_script_path)
autoclave_sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(autoclave_sync)

# Import functions
switch_to_raspberry_pi = autoclave_sync.switch_to_raspberry_pi
switch_to_autoclave = autoclave_sync.switch_to_autoclave
mount_drive = autoclave_sync.mount_drive
upload_files = autoclave_sync.upload_files
unmount_drive = autoclave_sync.unmount_drive
get_gpio_state = autoclave_sync.get_gpio_state
MOUNT_POINT = autoclave_sync.MOUNT_POINT
USB_LABEL = autoclave_sync.USB_LABEL
FIREBASE_BUCKET = autoclave_sync.FIREBASE_BUCKET

# --- CONFIGURATION ---
FIREBASE_KEY_PATH = "/home/medifocal/service-account.json"
CHECK_INTERVAL = 10  # Check for commands every 10 seconds

# Global variables
db = None
_gpio_chip = None
_gpio_line = None
_gpio_process = None

def init_firestore():
    """Initialize Firebase Firestore for remote commands"""
    global db
    if db:
        return True
    
    if not firebase_admin._apps:
        if not autoclave_sync.init_firebase():
            return False
    
    db = firestore.client()
    print("✅ Firestore initialized for remote control")
    return True

def update_status(online=True, last_sync=None, files_uploaded=0, last_status="", last_error=""):
    """Update Pi status in Firestore with detailed information"""
    global db
    if not db:
        return
    
    try:
        status_ref = db.collection('status').document('pi')
        status_data = {
            'online': online,
            'lastSync': last_sync or firestore.SERVER_TIMESTAMP,
            'filesUploaded': files_uploaded,
            'lastStatus': last_status,
            'lastError': last_error,
            'timestamp': firestore.SERVER_TIMESTAMP
        }
        status_ref.set(status_data, merge=True)
    except Exception as e:
        print(f"⚠️  Failed to update status: {e}")

def check_for_commands():
    """Check Firestore for pending commands"""
    global db
    if not db:
        return None
    
    try:
        # Get pending commands
        commands_ref = db.collection('commands')
        query = commands_ref.where('status', '==', 'pending').limit(1)
        docs = query.stream()
        
        for doc in docs:
            command_data = doc.to_dict()
            command_id = doc.id
            
            # Mark as processing
            db.collection('commands').document(command_id).update({
                'status': 'processing',
                'processed_at': firestore.SERVER_TIMESTAMP
            })
            
            return command_data, command_id
    except Exception as e:
        print(f"⚠️  Error checking commands: {e}")
    
    return None

def mark_command_complete(command_id, success=True, message=""):
    """Mark command as complete"""
    global db
    if not db:
        return
    
    try:
        db.collection('commands').document(command_id).update({
            'status': 'completed' if success else 'failed',
            'completed_at': firestore.SERVER_TIMESTAMP,
            'message': message
        })
    except Exception as e:
        print(f"⚠️  Failed to mark command complete: {e}")

def log_sync_history(files_uploaded, status="completed", details="", error="", files_list=None):
    """Log detailed sync operation to history"""
    global db
    if not db:
        return
    
    try:
        history_data = {
            'timestamp': firestore.SERVER_TIMESTAMP,
            'filesUploaded': files_uploaded,
            'status': status,
            'details': details,
            'error': error,
            'files': files_list or []
        }
        db.collection('sync_history').add(history_data)
    except Exception as e:
        print(f"⚠️  Failed to log history: {e}")

def run_sync_cycle():
    """Run one complete sync cycle with detailed logging"""
    import datetime
    
    sync_start_time = datetime.datetime.now()
    sync_details = []
    files_list = []
    error_message = ""
    
    print("\n" + "="*60)
    print("AUTOCLAVE SYNC CYCLE STARTING (Remote Triggered)")
    print("="*60 + "\n")
    sync_details.append("Sync cycle started")
    
    try:
        # Step 1: Switch GPIO
        sync_details.append("Switching GPIO to HIGH...")
        if not switch_to_raspberry_pi():
            error_message = "Failed to switch GPIO to Raspberry Pi"
            sync_details.append(f"❌ {error_message}")
            return False, error_message, sync_details, files_list
        
        sync_details.append("✅ GPIO switched to HIGH (3.3V)")
        
        # Step 2: Verify GPIO
        gpio_state = get_gpio_state()
        if gpio_state is None:
            sync_details.append("✅ GPIO confirmed HIGH (gpioset process running)")
        elif gpio_state != 1:
            error_message = f"GPIO not HIGH (state: {gpio_state})"
            sync_details.append(f"❌ {error_message}")
            return False, error_message, sync_details, files_list
        
        # Step 3: Mount USB
        sync_details.append("Mounting USB drive...")
        mount_location = mount_drive()
        if not mount_location:
            error_message = "Could not find or mount USB drive"
            sync_details.append(f"❌ {error_message}")
            return False, error_message, sync_details, files_list
        
        sync_details.append(f"✅ USB drive mounted at {mount_location}")
        
        # Step 4: Find files
        import glob
        files = []
        if os.path.exists(mount_location):
            files.extend([f for f in glob.glob(f"{mount_location}/*") if os.path.isfile(f)])
            log_dir = os.path.join(mount_location, "LOG")
            if os.path.exists(log_dir):
                files.extend([f for f in glob.glob(f"{log_dir}/*") if os.path.isfile(f)])
        
        if files:
            sync_details.append(f"📁 Found {len(files)} file(s) on USB")
            for f in files:
                file_name = os.path.basename(f)
                file_size = os.path.getsize(f)
                files_list.append({
                    'name': file_name,
                    'size': file_size,
                    'path': os.path.relpath(f, mount_location)
                })
                sync_details.append(f"   - {file_name} ({file_size} bytes)")
        else:
            sync_details.append("⚠️  No files found on USB drive")
        
        # Step 5: Upload files
        try:
            sync_details.append("📤 Uploading files to Firebase...")
            uploaded = upload_files(mount_location)
            
            if uploaded > 0:
                sync_details.append(f"✅ Upload complete: {uploaded} file(s) uploaded")
                upload_success = True
                success_message = f"Successfully uploaded {uploaded} file(s)"
            else:
                sync_details.append("⚠️  No files were uploaded")
                upload_success = True  # Not an error, just no files
                success_message = "Sync completed (no files to upload)"
        except Exception as e:
            error_message = f"Upload error: {str(e)}"
            sync_details.append(f"❌ {error_message}")
            upload_success = False
            success_message = error_message
        finally:
            # Step 6: Unmount
            sync_details.append("Unmounting USB drive...")
            unmount_drive()
            sync_details.append("✅ USB drive unmounted")
        
        sync_end_time = datetime.datetime.now()
        duration = (sync_end_time - sync_start_time).total_seconds()
        sync_details.append(f"⏱️  Sync duration: {duration:.1f} seconds")
        
        return upload_success, success_message, sync_details, files_list
        
    except Exception as e:
        error_message = f"Unexpected error: {str(e)}"
        sync_details.append(f"❌ {error_message}")
        return False, error_message, sync_details, files_list
        
    finally:
        # Step 7: Switch back
        sync_details.append("Switching GPIO back to Autoclave...")
        print("\n" + "="*60)
        print("SWITCHING BACK TO AUTOCLAVE")
        print("="*60)
        switch_to_autoclave()
        sync_details.append("✅ GPIO switched to LOW (0V) - Autoclave")

def main_loop():
    """Main loop - check for commands and execute"""
    print("="*60)
    print("AUTOCLAVE REMOTE CONTROL SERVICE")
    print("="*60)
    print(f"Checking for commands every {CHECK_INTERVAL} seconds...")
    print("Press Ctrl+C to stop")
    print("")
    
    # Initialize
    if not init_firestore():
        print("❌ Failed to initialize Firestore")
        return
    
    # Update status as online
    update_status(online=True)
    
    try:
        while True:
            # Check for commands
            command_data = check_for_commands()
            
            if command_data:
                command_type = command_data.get('type', 'unknown')
                command_id = command_data[1] if isinstance(command_data, tuple) else None
                
                if isinstance(command_data, tuple):
                    command_id = command_data[1]
                    command_data = command_data[0]
                
                if command_type == 'sync':
                    print(f"\n🔄 Remote sync command received!")
                    success, message, details, files_list = run_sync_cycle()
                    
                    # Prepare detailed message
                    details_text = "\n".join(details)
                    error_text = message if not success else ""
                    
                    if command_id:
                        mark_command_complete(command_id, success, message)
                    
                    # Update status with detailed information
                    files_count = len(files_list) if files_list else 0
                    status_text = "✅ Success" if success else "❌ Failed"
                    
                    update_status(
                        online=True, 
                        last_sync=time.time(), 
                        files_uploaded=files_count,
                        last_status=status_text,
                        last_error=error_text
                    )
                    
                    # Log detailed history
                    log_sync_history(
                        files_uploaded=files_count,
                        status="completed" if success else "failed",
                        details=details_text,
                        error=error_text,
                        files_list=files_list
                    )
                    
                    print(f"\n📊 Sync Report:")
                    print(f"   Status: {status_text}")
                    print(f"   Files: {files_count}")
                    print(f"   Message: {message}")
                else:
                    print(f"⚠️  Unknown command type: {command_type}")
                    if command_id:
                        mark_command_complete(command_id, False, f"Unknown command type: {command_type}")
            
            # Update online status periodically
            update_status(online=True)
            
            # Wait before next check
            time.sleep(CHECK_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Shutting down...")
        update_status(online=False)
    except Exception as e:
        print(f"\n❌ Error in main loop: {e}")
        update_status(online=False)

if __name__ == "__main__":
    main_loop()

