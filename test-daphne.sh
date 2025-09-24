#!/bin/bash

echo "=== Testing Daphne Server Setup ==="
echo ""

# Test if we can run daphne directly
echo "1. Testing direct Daphne execution..."
cd /home/keesephillips/instant_message
source venv/bin/activate

# Test if daphne command works
if command -v daphne >/dev/null 2>&1; then
    echo "✅ Daphne command found"
    daphne --version
else
    echo "❌ Daphne command not found"
    exit 1
fi

echo ""
echo "2. Testing SSL certificates..."
if [ -f "selfsigned.key" ] && [ -f "selfsigned.crt" ]; then
    echo "✅ SSL certificates found"
    echo "   Key file: $(ls -la selfsigned.key)"
    echo "   Cert file: $(ls -la selfsigned.crt)"
else
    echo "❌ SSL certificates not found"
    exit 1
fi

echo ""
echo "3. Testing Django application..."
if python manage.py check >/dev/null 2>&1; then
    echo "✅ Django application check passed"
else
    echo "❌ Django application check failed"
    echo "Running check again with output:"
    python manage.py check
fi

echo ""
echo "=== Ready to Start Service ==="
echo "Run these commands to start the service:"
echo "  sudo cp harmonizing-daphne-script.service /etc/systemd/system/harmonizing-daphne.service"
echo "  sudo systemctl daemon-reload"
echo "  sudo systemctl enable harmonizing-daphne"
echo "  sudo systemctl start harmonizing-daphne"
echo ""
echo "Then access your server at: https://192.168.50.124:8090"
