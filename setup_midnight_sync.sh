#!/bin/bash
# Setup script to add autoclave sync to cron for daily midnight execution

SCRIPT_PATH="/home/medifocal/medifocal-autoclave/autoclave_sync.py"
CRON_LOG="/var/log/autoclave_sync.log"

echo "=== Setting up Midnight Sync ==="
echo ""

# Check if script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ Script not found at $SCRIPT_PATH"
    exit 1
fi

# Make sure script is executable
chmod +x "$SCRIPT_PATH"

# Add cron job for midnight (00:00) every day
# Using sudo python3 to ensure GPIO access
CRON_JOB="0 0 * * * /usr/bin/sudo /usr/bin/python3 $SCRIPT_PATH >> $CRON_LOG 2>&1"

# Check if cron job already exists
if crontab -l 2>/dev/null | grep -q "$SCRIPT_PATH"; then
    echo "⚠️  Cron job already exists, updating..."
    # Remove old cron job
    crontab -l 2>/dev/null | grep -v "$SCRIPT_PATH" | crontab -
fi

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "✅ Cron job added for midnight sync"
echo ""
echo "Cron job: $CRON_JOB"
echo ""
echo "Current cron jobs:"
crontab -l | grep -E "autoclave|midnight" || echo "  (none found)"

echo ""
echo "✅ Setup complete!"
echo "Sync will run automatically at midnight (00:00) every day"
echo "Logs will be written to: $CRON_LOG"
echo ""
echo "To view logs: sudo tail -f $CRON_LOG"
echo "To test manually: sudo python3 $SCRIPT_PATH"
