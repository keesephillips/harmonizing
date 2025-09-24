#!/bin/bash

# Monitor Daphne server status
echo "=== Harmonizing Daphne Server Status ==="
echo "Date: $(date)"
echo ""

# Check if service is running
if systemctl is-active --quiet harmonizing-daphne; then
    echo "✅ Service Status: RUNNING"
else
    echo "❌ Service Status: NOT RUNNING"
fi

echo ""
echo "=== Recent Logs ==="
journalctl -u harmonizing-daphne --no-pager -n 20

echo ""
echo "=== Service Management Commands ==="
echo "Start:   sudo systemctl start harmonizing-daphne"
echo "Stop:    sudo systemctl stop harmonizing-daphne"
echo "Restart: sudo systemctl restart harmonizing-daphne"
echo "Status:  sudo systemctl status harmonizing-daphne"
echo "Logs:    journalctl -u harmonizing-daphne -f"
