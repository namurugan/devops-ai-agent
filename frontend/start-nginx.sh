#!/bin/sh
# Startup script to substitute environment variables in nginx config

# Default backend URL for Docker Compose (internal DNS)
# On Render, set BACKEND_URL to your backend service URL (e.g., https://your-backend.onrender.com)
DEFAULT_BACKEND_URL="http://backend:8000"
BACKEND_URL=${BACKEND_URL:-$DEFAULT_BACKEND_URL}

# Ensure BACKEND_URL doesn't end with / for proxy_pass
BACKEND_URL=$(echo "$BACKEND_URL" | sed 's:/*$::')

# Safety check: Prevent loop if BACKEND_URL points to frontend or is invalid
if echo "$BACKEND_URL" | grep -q "frontend\|localhost\|127.0.0.1"; then
    echo "ERROR: BACKEND_URL appears to point to frontend or localhost!"
    echo "BACKEND_URL: $BACKEND_URL"
    echo "This will cause a routing loop. Please set BACKEND_URL to your backend service URL."
    exit 1
fi

# Export for envsubst
export BACKEND_URL

# Substitute BACKEND_URL in nginx config template
envsubst '${BACKEND_URL}' < /etc/nginx/templates/default.conf.template > /etc/nginx/conf.d/default.conf

echo "=========================================="
echo "Nginx configured with BACKEND_URL: $BACKEND_URL"
echo "=========================================="

# Debug: Show the generated config (first few lines)
echo "Generated nginx config (first 30 lines):"
head -n 30 /etc/nginx/conf.d/default.conf || echo "Could not read config file"

# Verify the generated config
if [ ! -f /etc/nginx/conf.d/default.conf ]; then
    echo "ERROR: Failed to generate nginx config!"
    exit 1
fi

# Verify BACKEND_URL was substituted
if grep -q '\${BACKEND_URL}' /etc/nginx/conf.d/default.conf; then
    echo "WARNING: BACKEND_URL was not substituted! Check environment variable."
    echo "Current BACKEND_URL value: $BACKEND_URL"
    exit 1
fi

# Show the proxy_pass line to verify it's correct
echo "Proxy configuration:"
grep "proxy_pass" /etc/nginx/conf.d/default.conf || echo "Could not find proxy_pass in config"

# Start nginx
exec nginx -g "daemon off;"
