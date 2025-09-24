#!/bin/bash

# Start Django server with HTTPS support
# This script starts the Django development server with SSL/HTTPS support
# Required for Spotify OAuth integration

echo "🔐 Starting Instant Message Chat with HTTPS support..."
echo "📡 Server will be available at: https://harmonizing.net"
echo "🎵 Spotify OAuth callback: https://harmonizing.net/callback/"
echo ""
echo "⚠️  Note: Browser will show security warning for self-signed certificate."
echo "   Click 'Advanced' → 'Proceed to harmonizing.net (unsafe)' to continue."
echo ""
echo "🛑 Press Ctrl+C to stop the server"
echo ""

# Check if SSL certificates exist
if [ ! -f "ssl/cert.pem" ] || [ ! -f "ssl/key.pem" ]; then
    echo "❌ SSL certificates not found!"
    echo "🔧 Creating self-signed SSL certificate..."
    mkdir -p ssl
    openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes \
        -subj "/C=US/ST=State/L=City/O=Organization/CN=harmonizing.net"
    echo "✅ SSL certificate created successfully"
    echo ""
fi

# Check if required packages are installed
echo "🔍 Checking required packages..."
python3 -c "import daphne; print('✅ Daphne installed')" 2>/dev/null || {
    echo "❌ Daphne not found. Installing..."
    pip3 install daphne
}
python3 -c "import channels; print('✅ Django Channels installed')" 2>/dev/null || {
    echo "❌ Django Channels not found. Installing..."
    pip3 install channels channels-redis
}

# Check if Redis is running
echo "🔴 Checking Redis server..."
redis-cli ping > /dev/null 2>&1 && {
    echo "✅ Redis server is running"
} || {
    echo "❌ Redis server is not running!"
    echo "   Start Redis with: sudo systemctl start redis-server"
    echo "   Or install with: sudo apt install redis-server"
    echo ""
}

# Check for .env file and Spotify credentials
echo "🎵 Checking Spotify OAuth configuration..."
if [ ! -f ".env" ]; then
    echo "⚠️  WARNING: .env file not found!"
    echo "   Run: ./setup_spotify.sh to configure Spotify integration."
    echo ""
else
    # Source .env file if it exists
    source .env 2>/dev/null || true
    
    if [ -z "$SPOTIFY_CLIENT_ID" ] || [ "$SPOTIFY_CLIENT_ID" = "your_spotify_client_id" ]; then
        echo "⚠️  WARNING: Spotify Client ID not configured in .env file!"
        echo "   Run: ./setup_spotify.sh to configure Spotify integration."
        echo ""
    elif [ -z "$SPOTIFY_CLIENT_SECRET" ] || [ "$SPOTIFY_CLIENT_SECRET" = "your_spotify_client_secret" ]; then
        echo "⚠️  WARNING: Spotify Client Secret not configured in .env file!"
        echo "   Run: ./setup_spotify.sh to configure Spotify integration."
        echo ""
    else
        echo "✅ Spotify credentials loaded from .env file"
    fi
fi

# Start the HTTPS server with WebSocket support
echo "🚀 Starting HTTPS server with WebSocket support..."

# Set Django settings and start server with SSL using endpoint syntax
export DJANGO_SETTINGS_MODULE=instant_message.settings
exec daphne -e ssl:8090:privateKey=selfsigned.key:certKey=selfsigned.crt:interface=0.0.0.0 instant_message.asgi:application
#  daphne -e ssl:8000:privateKey=ssl/key.pem:certKey=ssl/cert.pem instant_message.asgi:application
