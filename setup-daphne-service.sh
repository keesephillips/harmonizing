#!/bin/bash

echo "=== Setting up Harmonizing Daphne Service ==="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "❌ Please run this script as a regular user, not as root"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please create it first:"
    echo "   python3 -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Check if SSL certificates exist
if [ ! -f "selfsigned.key" ] || [ ! -f "selfsigned.crt" ]; then
    echo "❌ SSL certificates not found. Please create them first:"
    echo "   openssl req -x509 -newkey rsa:4096 -keyout selfsigned.key -out selfsigned.crt -days 365 -nodes -subj '/C=US/ST=State/L=City/O=Organization/CN=192.168.50.124'"
    exit 1
fi

echo "✅ Virtual environment found"
echo "✅ SSL certificates found"
echo ""

echo "=== Installation Instructions ==="
echo ""
echo "1. Copy the service file to systemd directory:"
echo "   sudo cp harmonizing-daphne-script.service /etc/systemd/system/harmonizing-daphne.service"
echo ""
echo "2. Reload systemd and enable the service:"
echo "   sudo systemctl daemon-reload"
echo "   sudo systemctl enable harmonizing-daphne"
echo ""
echo "3. Start the service:"
echo "   sudo systemctl start harmonizing-daphne"
echo ""
echo "4. Check status:"
echo "   sudo systemctl status harmonizing-daphne"
echo "   ./monitor-daphne.sh"
echo ""
echo "=== Service Management Commands ==="
echo "Start:   sudo systemctl start harmonizing-daphne"
echo "Stop:    sudo systemctl stop harmonizing-daphne"
echo "Restart: sudo systemctl restart harmonizing-daphne"
echo "Status:  sudo systemctl status harmonizing-daphne"
echo "Logs:    journalctl -u harmonizing-daphne -f"
echo ""
echo "=== Access Information ==="
echo "Your server will be available at: https://192.168.50.124:8090"
echo "Note: You'll need to accept the self-signed certificate in your browser"
echo ""
echo "=== Files Created ==="
echo "✅ harmonizing-daphne.service - Direct systemd service"
echo "✅ harmonizing-daphne-script.service - Service using startup script"
echo "✅ start-daphne.sh - Startup script"
echo "✅ monitor-daphne.sh - Monitoring script"
echo "✅ setup-daphne-service.sh - This setup script"
