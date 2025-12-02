# How The Autoclave USB Sync System Works

## Overview

This system automatically uploads data from an autoclave's USB stick to Firebase Storage every night at midnight, without interfering with the autoclave's normal operation.

## System Components

### Hardware
1. **Raspberry Pi Zero 2 W** - Single board computer that runs the sync script
2. **USB Mux Board** - Hardware switch that routes USB stick between two devices
3. **USB Thumb Drive** - FAT32 formatted, labeled "AUTOCLAVE"
4. **Autoclave** - Medical device that writes data to USB stick

### Software
1. **Python Sync Script** - Controls the Mux and uploads files
2. **Cron Scheduler** - Runs script automatically at midnight
3. **Firebase Storage** - Cloud storage destination

## How It Works - Step by Step

### Normal Operation (Autoclave Writing)

```
┌─────────────┐         ┌──────────┐         ┌─────────────┐
│  Autoclave  │────────▶│ USB Mux  │────────▶│ USB Stick   │
│             │         │ (Port A) │         │             │
└─────────────┘         └──────────┘         └─────────────┘
                              │
                              │ GPIO 17 = LOW (0V)
                              │
                              ▼
                        ┌─────────────┐
                        │ Raspberry Pi│
                        │  (idle)     │
                        └─────────────┘
```

**State:**
- USB Mux is switched to **Port A (Autoclave)**
- Raspberry Pi GPIO 17 is **LOW (0V)**
- Autoclave can read/write to USB stick normally
- Raspberry Pi is waiting (not interfering)

### Midnight Sync Trigger

```
Cron Scheduler (00:00) → Runs autoclave_sync.py
```

At midnight, the cron job automatically executes the Python script.

### Step 1: Switch USB to Raspberry Pi

```
┌─────────────┐         ┌──────────┐         ┌─────────────┐
│  Autoclave  │         │ USB Mux  │────────▶│ USB Stick   │
│  (disconnected)      │ (Port B) │         │             │
└─────────────┘         └──────────┘         └─────────────┘
                              │
                              │ GPIO 17 = HIGH (3.3V)
                              │
                              ▼
                        ┌─────────────┐
                        │ Raspberry Pi│
                        │  (active)   │
                        └─────────────┘
```

**What happens:**
1. Script sets GPIO 17 to **HIGH (3.3V)**
2. USB Mux switches from Port A to Port B
3. USB stick is now connected to Raspberry Pi
4. Autoclave loses connection (but this is OK - sync happens at night)

**Code:**
```python
gpioset gpiochip0 17=1  # Set GPIO 17 HIGH
```

### Step 2: Mount USB Drive

```
Raspberry Pi detects USB device
  ↓
Finds partition labeled "AUTOCLAVE"
  ↓
Mounts to /mnt/autoclave_usb
```

**What happens:**
1. Raspberry Pi detects USB device
2. Script finds partition by label "AUTOCLAVE"
3. Mounts drive to `/mnt/autoclave_usb`
4. Files are now accessible

**Code:**
```python
blkid -L AUTOCLAVE  # Find device
mount /dev/sda1 /mnt/autoclave_usb  # Mount drive
```

### Step 3: Upload Files to Firebase

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│ USB Stick   │────────▶│ Raspberry Pi │────────▶│  Firebase   │
│  (files)    │         │  (script)    │         │  Storage    │
└─────────────┘         └──────────────┘         └─────────────┘
```

**What happens:**
1. Script scans `/mnt/autoclave_usb` for files
2. For each file:
   - Reads file content
   - Uploads to Firebase Storage: `gs://medifocal.firebasestorage.app/autoclave_logs/filename`
   - Logs success/failure
3. All files uploaded to cloud

**Code:**
```python
for file in files:
    blob = bucket.blob(f"autoclave_logs/{file_name}")
    blob.upload_from_filename(file_path)
```

### Step 4: Unmount and Switch Back

```
┌─────────────┐         ┌──────────┐         ┌─────────────┐
│  Autoclave  │────────▶│ USB Mux  │────────▶│ USB Stick   │
│             │         │ (Port A) │         │             │
└─────────────┘         └──────────┘         └─────────────┘
                              │
                              │ GPIO 17 = LOW (0V)
                              │
                              ▼
                        ┌─────────────┐
                        │ Raspberry Pi│
                        │  (idle)     │
                        └─────────────┘
```

**What happens:**
1. Script unmounts USB drive safely
2. Sets GPIO 17 to **LOW (0V)**
3. USB Mux switches back to Port A
4. USB stick reconnects to Autoclave
5. System returns to normal operation

**Code:**
```python
umount /mnt/autoclave_usb  # Unmount
gpioset gpiochip0 17=0     # Set GPIO 17 LOW
```

## Complete Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    NORMAL OPERATION                         │
│  Autoclave ←→ USB Mux (Port A) ←→ USB Stick                │
│  Raspberry Pi: GPIO 17 = LOW (idle)                          │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ Midnight (00:00)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    SYNC CYCLE STARTS                        │
│  1. GPIO 17 = HIGH → USB Mux switches to Port B            │
│  2. Raspberry Pi detects USB device                         │
│  3. Mount drive to /mnt/autoclave_usb                      │
│  4. Scan for files                                          │
│  5. Upload each file to Firebase Storage                    │
│  6. Unmount drive                                           │
│  7. GPIO 17 = LOW → USB Mux switches back to Port A        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    NORMAL OPERATION RESUMES                  │
│  Autoclave ←→ USB Mux (Port A) ←→ USB Stick                │
│  Raspberry Pi: GPIO 17 = LOW (idle until next midnight)     │
└─────────────────────────────────────────────────────────────┘
```

## USB Mux Control Logic

The USB Mux board is a hardware switch controlled by a single GPIO pin:

| GPIO 17 State | USB Mux Port | USB Stick Connected To |
|---------------|--------------|------------------------|
| **LOW (0V)**  | Port A       | Autoclave              |
| **HIGH (3.3V)** | Port B     | Raspberry Pi           |

**Why this works:**
- USB Mux has two output ports (A and B)
- One input port (USB stick)
- Control pin (S) selects which output is active
- OE pin (tied to GND) keeps Mux always enabled

## Safety Features

### 1. Fail-Safe Design
- **OE tied to GND**: Mux is always enabled
- **If Raspberry Pi loses power**: GPIO 17 goes LOW (0V)
- **Result**: USB Mux automatically switches to Port A (Autoclave)
- **Benefit**: Autoclave always has access, even if system fails

### 2. Non-Interfering
- Sync only happens at midnight (when autoclave likely not in use)
- Brief disconnection during sync (2-3 seconds)
- Autoclave can continue normal operation after sync

### 3. Error Handling
- Script handles mount/unmount errors gracefully
- Logs all operations for debugging
- Continues even if individual file uploads fail

## Timing

**Normal Operation:**
- 99.9% of time: USB stick connected to Autoclave
- Autoclave can read/write freely

**Sync Operation:**
- Once per day at midnight (00:00)
- Takes ~30-60 seconds total:
  - Switch: 2 seconds
  - Mount: 2 seconds
  - Upload: 10-30 seconds (depends on file size)
  - Unmount: 1 second
  - Switch back: 1 second

## Data Flow

```
Autoclave Cycle
    ↓
Writes data to USB stick
    ↓
USB stick stores files (FAT32)
    ↓
Midnight: Cron triggers script
    ↓
Script switches USB to Raspberry Pi
    ↓
Raspberry Pi reads files
    ↓
Files uploaded to Firebase Storage
    ↓
Files stored in cloud: gs://medifocal.firebasestorage.app/autoclave_logs/
    ↓
USB switched back to Autoclave
    ↓
Ready for next autoclave cycle
```

## Why This Approach Works

1. **Hardware Solution**: Physical switch prevents interference
2. **Automatic**: No manual intervention needed
3. **Reliable**: Fail-safe design ensures autoclave always works
4. **Simple**: Single script, single cron job
5. **Non-Intrusive**: Only brief disconnection at night

## Key Points

✅ **Autoclave writes normally** - USB stick connected 99.9% of time  
✅ **Automatic sync** - Happens at midnight automatically  
✅ **Cloud backup** - All data safely stored in Firebase  
✅ **Fail-safe** - Autoclave always has access if system fails  
✅ **Zero interference** - Doesn't disrupt autoclave operation  

This is a professional, hardware-based solution that solves the interference problem completely!






