#!/bin/bash

# Enhanced SSL Certificate Generator for Instant Message Chat
# This script creates self-signed SSL certificates with modern security settings

echo "🔐 Generating Enhanced Self-Signed SSL Certificate..."
echo "📍 Target Domain: harmonizing.net"
echo "📍 Target IP: 192.168.50.124"
echo ""

# Create SSL directory if it doesn't exist
mkdir -p ssl

# Remove existing certificates if they exist
if [ -f "ssl/cert.pem" ] || [ -f "ssl/key.pem" ]; then
    echo "⚠️  Existing certificates found. Backing up..."
    timestamp=$(date +%Y%m%d_%H%M%S)
    [ -f "ssl/cert.pem" ] && mv ssl/cert.pem ssl/cert.pem.backup_$timestamp
    [ -f "ssl/key.pem" ] && mv ssl/key.pem ssl/key.pem.backup_$timestamp
    echo "✅ Existing certificates backed up"
fi

# Create certificate configuration file for better control
cat > ssl/cert.conf << EOF
[req]
default_bits = 4096
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req

[dn]
C=US
ST=Development
L=LocalHost
O=InstantMessage
CN=harmonizing.net

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
DNS.2 = harmonizing.net
DNS.3 = www.harmonizing.net
DNS.4 = 192.168.50.124
IP.1 = 127.0.0.1
IP.2 = 192.168.50.124
EOF

# Generate private key and certificate
echo "🔑 Generating 4096-bit RSA private key..."
openssl genrsa -out ssl/key.pem 4096

echo "📜 Generating certificate signing request..."
openssl req -new -key ssl/key.pem -out ssl/cert.csr -config ssl/cert.conf

echo "🎫 Creating self-signed certificate (valid for 1 year)..."
openssl x509 -req -in ssl/cert.csr -signkey ssl/key.pem -out ssl/cert.pem -days 365 -extensions v3_req -extfile ssl/cert.conf

# Clean up temporary files
rm ssl/cert.csr ssl/cert.conf

# Set proper permissions
chmod 600 ssl/key.pem
chmod 644 ssl/cert.pem

echo ""
echo "✅ SSL Certificate generated successfully!"
echo ""
echo "📋 Certificate Details:"
openssl x509 -in ssl/cert.pem -text -noout | grep -E "(Subject:|Not Before|Not After|Subject Alternative Name)" -A 1

echo ""
echo "🚀 You can now start the HTTPS server with:"
echo "   ./scripts/start-daphne.sh"
echo ""
echo "🌐 Your server will be available at:"
echo "   https://harmonizing.net"
echo "   https://www.harmonizing.net"
echo "   https://192.168.50.124:8000"
echo "   https://localhost:8000"
echo ""
echo "⚠️  Note: Browsers will show a security warning for self-signed certificates."
echo "   Click 'Advanced' → 'Proceed to site (unsafe)' to continue."
