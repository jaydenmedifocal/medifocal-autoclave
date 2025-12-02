# USB Mux Control - Proper GPIO Switching

## USB Switch/Multiplexer (CE08366 - The Pi Hut)

### Pin Configuration

| Pin | Function | Connection | State |
|-----|----------|------------|-------|
| **OE** | Output Enable | **Pin 6 (GND)** | Always LOW (0) - keeps switch enabled |
| **S** | SELECT | **Pin 11 (GPIO 17)** | Controls which port is active |
| **VCC** | Power | **Pin 2 (5V)** | Powers the Mux board |
| **3.3V** | Output | Not used | Available for other uses |

### Switching Logic

| OE | SELECT (GPIO 17) | Connection |
|----|------------------|------------|
| 0 (GND) | 0 (LOW/0V) | USB Type-A → **Port A (Autoclave)** |
| 0 (GND) | 1 (HIGH/3.3V) | USB Type-A → **Port B (Raspberry Pi)** |
| 1 (HIGH) | X | Disconnected |

### Important Notes

1. **OE is tied to GND** - This means the switch is always enabled
2. **SELECT pin needs 3.3V** - GPIO HIGH = 3.3V = Port B (Raspberry Pi)
3. **GPIO LOW = 0V** - Port A (Autoclave) - this is the default
4. **gpioset maintains state** - The GPIO line stays HIGH/LOW while the process runs

### GPIO Control Method

The script uses `gpioset` which:
- Sets the GPIO line to the specified value
- **Maintains the state** while the process is running
- Releases the line when the process exits (GPIO defaults to LOW)

### Proper Switching Sequence

1. **Switch to Raspberry Pi:**
   ```bash
   sudo gpioset --chip gpiochip0 17=1
   # GPIO 17 = HIGH (3.3V) → SELECT = 1 → Port B (Raspberry Pi)
   ```

2. **Wait for USB initialization** (2-5 seconds)

3. **Mount and read USB**

4. **Switch back to Autoclave:**
   ```bash
   sudo gpioset --chip gpiochip0 17=0
   # GPIO 17 = LOW (0V) → SELECT = 0 → Port A (Autoclave)
   ```

### Troubleshooting

If GPIO switching isn't working:

1. **Check GPIO state:**
   ```bash
   sudo gpioget --chip gpiochip0 17
   ```

2. **Kill any processes holding GPIO:**
   ```bash
   sudo pkill -9 gpioset
   ```

3. **Test manually:**
   ```bash
   sudo gpioset --chip gpiochip0 17=1  # Switch to Pi
   # Check if USB appears
   lsblk
   sudo gpioset --chip gpiochip0 17=0  # Switch back
   ```

4. **Verify wiring:**
   - OE → GND (Pin 6)
   - S → GPIO 17 (Pin 11)
   - VCC → 5V (Pin 2)

### Default State

- **OE = LOW (GND)** - Switch enabled
- **SELECT = LOW (default)** - Port A (Autoclave) active
- **If Raspberry Pi loses power** → GPIO goes LOW → Defaults to Autoclave ✅

This ensures the Autoclave always has access if the system fails!





