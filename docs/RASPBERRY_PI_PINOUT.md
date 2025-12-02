# Raspberry Pi 4 B / Zero 2 W Pinout for USB Mux

## Pinout Diagram

```
Raspberry Pi 4 B / Zero 2 W GPIO Header (40-pin)

    3.3V  [1]  [2]  5V      ← VCC (USB Mux power)
    GPIO2 [3]  [4]  5V
    GPIO3 [5]  [6]  GND     ← GND (USB Mux ground + OE)
    GPIO4 [7]  [8]  GPIO14
         [9]  [10] GPIO15
GPIO17 [11]  [12] GPIO18   ← S (Select/Control pin)
GPIO27 [13]  [14] GND
GPIO22 [15]  [16] GPIO23
    3.3V [17]  [18] GPIO24
GPIO10 [19]  [20] GND
GPIO9  [21]  [22] GPIO25
GPIO11 [23]  [24] GPIO8
     GND [25]  [26] GPIO7
GPIO0  [27]  [28] GPIO1
GPIO5  [29]  [30] GND
GPIO6  [31]  [32] GPIO12
GPIO13 [33]  [34] GND
GPIO19 [35]  [36] GPIO16
GPIO26 [37]  [38] GPIO20
     GND [39]  [40] GPIO21
```

## USB Mux Connections

| USB Mux Pin | Raspberry Pi Pin | Function | Notes |
|-------------|------------------|----------|-------|
| **VCC** | **Pin 2 (5V)** | Power | Provides 5V to USB Mux board |
| **GND** | **Pin 6 (GND)** | Ground | Common ground reference |
| **S** (Select) | **Pin 11 (GPIO 17 / BCM 17)** | Control | HIGH = Raspberry Pi, LOW = Autoclave |
| **OE** (Output Enable) | **Pin 6 (GND)** | Enable | Tie to GND to keep Mux always enabled |

## Wiring Details

### Power Connection
- **VCC** → **Pin 2 (5V)**
  - Provides 5V power to the USB Mux board
  - Pin 2 is a 5V power rail (not GPIO)

### Ground Connection
- **GND** → **Pin 6 (GND)**
  - Common ground for the circuit
  - **OE** can share this same pin (connect both GND and OE to Pin 6)

### Control Signal
- **S (Select)** → **Pin 11 (GPIO 17 / BCM 17)**
  - This is a GPIO pin that we control via software
  - **HIGH (3.3V)** = USB stick connected to Raspberry Pi (Port B)
  - **LOW (0V)** = USB stick connected to Autoclave (Port A)

### Output Enable
- **OE** → **Pin 6 (GND)**
  - Tying OE to ground keeps the Mux always enabled
  - This ensures fail-safe: if Raspberry Pi loses power, S pin goes LOW, defaulting to Autoclave

## Physical Wiring

```
USB Mux Board                    Raspberry Pi 4 B / Zero 2 W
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
└─────────────┘                 └──────────────────┘
```

## Pin Reference

### Pin 2 - 5V Power
- **Physical Location**: Top row, 2nd pin from left
- **Voltage**: 5V
- **Current**: Can supply up to ~1.5A (depending on power supply)
- **Use**: Power the USB Mux board

### Pin 6 - Ground
- **Physical Location**: Top row, 3rd pin from left
- **Voltage**: 0V (Ground)
- **Use**: Common ground for VCC return and OE enable

### Pin 11 - GPIO 17 (BCM)
- **Physical Location**: Bottom row, 6th pin from left
- **Type**: GPIO (General Purpose Input/Output)
- **Voltage**: 3.3V when HIGH, 0V when LOW
- **Use**: Control signal for USB Mux switching

## Safety Notes

1. **Power Polarity**: Make sure VCC goes to 5V pin, not 3.3V pin
2. **Ground**: Always connect GND - required for circuit to work
3. **GPIO Voltage**: GPIO pins are 3.3V, not 5V. USB Mux should accept 3.3V logic
4. **Current Draw**: USB Mux should draw minimal current (<100mA typically)
5. **Fail-Safe**: OE tied to GND ensures Mux defaults to Autoclave if Pi loses power

## Testing Connections

### Test Power
```bash
# Check if 5V is present (use multimeter)
# Should read ~5V between Pin 2 and Pin 6
```

### Test GPIO Control
```bash
# Set GPIO 17 HIGH (switch to Raspberry Pi)
sudo gpioset gpiochip0 17=1

# Set GPIO 17 LOW (switch to Autoclave)
sudo gpioset gpiochip0 17=0
```

### Visual Check
- When GPIO 17 = HIGH: USB stick should be visible to Raspberry Pi
- When GPIO 17 = LOW: USB stick should be visible to Autoclave

## Alternative Pin Options

If Pin 11 (GPIO 17) is not available, you can use any other GPIO pin:

| GPIO Pin | Physical Pin | BCM Number |
|----------|--------------|------------|
| GPIO 17  | Pin 11       | 17         |
| GPIO 18  | Pin 12       | 18         |
| GPIO 27  | Pin 13       | 27         |
| GPIO 22  | Pin 15       | 22         |
| GPIO 23  | Pin 16       | 23         |

**To use a different pin:**
1. Update `GPIO_LINE` in `autoclave_sync.py` with the BCM number
2. Update wiring to the new physical pin

## Complete Connection Summary

```
USB Mux → Raspberry Pi 4 B / Zero 2 W
──────────────────────────────────────
VCC  → Pin 2  (5V)
GND  → Pin 6  (GND)
OE   → Pin 6  (GND) - shared with GND
S    → Pin 11 (GPIO 17 / BCM 17)
```

That's it! Just 4 connections (3 wires if you share GND/OE).

## Raspberry Pi 4 B Specific Notes

### USB Port Selection
Raspberry Pi 4 B has **4 USB-A ports**:
- **2x USB 3.0 ports** (blue) - Ports 1 & 2
- **2x USB 2.0 ports** (black) - Ports 3 & 4

**Recommended:** Use a **USB 2.0 port** (black) for the USB Mux connection:
- USB 2.0 is sufficient for the USB stick data transfer
- Leaves USB 3.0 ports free for other high-speed devices
- More stable for this application

**Connection:**
- USB Mux "Micro USB B" port → Raspberry Pi 4 B USB-A port (any of the 4 ports)
- Use a standard USB-A to Micro-USB-B cable

### GPIO Configuration
- **GPIO Chip:** `/dev/gpiochip0` (same as Pi Zero 2 W)
- **GPIO Line:** `17` (BCM GPIO 17, Physical Pin 11)
- **No changes needed** - code works as-is!

### Power Requirements
- Raspberry Pi 4 B requires **5V/3A power supply** (official supply recommended)
- USB Mux draws < 100mA, well within Pi 4 B's capacity
- Pi 4 B can power USB Mux from 5V GPIO pin (Pin 2)

### Performance
- Pi 4 B is more powerful than Pi Zero 2 W
- Faster file uploads to Firebase
- Better WiFi performance
- No performance concerns for this application


