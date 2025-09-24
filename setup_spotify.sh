#!/bin/bash

echo "🎵 Spotify OAuth Setup for Instant Message Chat"
echo "=============================================="
echo ""
echo "You need to create a Spotify app to get the required credentials."
echo ""
echo "📋 Step 1: Create a Spotify App"
echo "1. Go to: https://developer.spotify.com/dashboard/"
echo "2. Log in with your Spotify account"
echo "3. Click 'Create an App'"
echo "4. Fill in the details:"
echo "   - App name: Instant Message Chat"
echo "   - App description: Real-time chat application with Spotify integration"
echo "5. Click 'Save'"
echo "6. In your app settings, add this Redirect URI:"
echo "   https://harmonizing.net/callback/"
echo ""
echo "📋 Step 2: Get Your Credentials"
echo "1. From your Spotify app dashboard, copy the 'Client ID'"
echo "2. Click 'Show client secret' and copy the 'Client Secret'"
echo ""

read -p "✏️  Enter your Spotify Client ID: " CLIENT_ID
read -p "✏️  Enter your Spotify Client Secret: " CLIENT_SECRET

if [ -z "$CLIENT_ID" ] || [ -z "$CLIENT_SECRET" ]; then
    echo "❌ Error: Both Client ID and Client Secret are required!"
    exit 1
fi

echo ""
echo "💾 Setting up .env file..."

# Create .env file with the credentials
cat > .env << EOF
# Spotify OAuth Configuration
SPOTIFY_CLIENT_ID=$CLIENT_ID
SPOTIFY_CLIENT_SECRET=$CLIENT_SECRET

# Django Configuration
SECRET_KEY=django-insecure-oc=_hpod4pa9436e!s4!u=5yml_&u$%illw*a1yoc_y=$jcxnh
DEBUG=True

# Redis Configuration
REDIS_URL=redis://127.0.0.1:6379
EOF

echo "✅ .env file created successfully!"

echo ""
echo "✅ Setup complete!"
echo ""
echo "🔧 Next steps:"
echo "1. Run: ./start_https.sh"
echo "2. Access your app at: https://harmonizing.net"
echo "3. Click 'Login with Spotify' to test the integration"
echo ""
echo "⚠️  Important: Make sure to add this Redirect URI in your Spotify app:"
echo "   https://harmonizing.net/callback/"
echo ""
echo "📝 Your credentials are now stored in .env file"
echo "   (This file is gitignored for security)"
