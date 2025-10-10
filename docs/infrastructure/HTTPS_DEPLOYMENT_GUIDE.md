# HTTPS Deployment Guide - Story 6

## Executive Summary

This document provides comprehensive guidance for implementing HTTPS enforcement across the TODO application infrastructure. HTTPS encryption is critical for protecting sensitive data in transit, including authentication tokens, user credentials, and personal information.

**Security Impact:**
- **Gap Addressed:** NET-02 (Missing HTTPS Enforcement) - HIGH severity
- **Protection:** Prevents man-in-the-middle (MITM) attacks, credential theft, token interception
- **Compliance:** Required for PCI DSS, HIPAA, GDPR, and modern browser security features
- **Prerequisites:** Required for HttpOnly Secure cookies (Story 4) to function in production

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [SSL/TLS Certificate Setup](#ssltls-certificate-setup)
4. [Nginx Configuration](#nginx-configuration)
5. [Application Configuration](#application-configuration)
6. [HSTS Configuration](#hsts-configuration)
7. [Testing & Validation](#testing--validation)
8. [Deployment Checklist](#deployment-checklist)
9. [Monitoring & Maintenance](#monitoring--maintenance)
10. [Troubleshooting](#troubleshooting)

---

## Overview

### What This Implements

- **HTTPS Enforcement:** All traffic redirected from HTTP (port 80) to HTTPS (port 443)
- **TLS 1.2/1.3:** Modern encryption protocols with strong cipher suites
- **SSL Certificates:** Automated certificate management with Let's Encrypt
- **HSTS Header:** Browser-level HTTPS enforcement with preload capability
- **Security Headers:** Additional headers for defense-in-depth

### Why This Matters

The application currently implements HttpOnly Secure cookies for refresh tokens (Story 4). These cookies have the `secure=True` flag, which means browsers will **ONLY** send them over HTTPS connections. Without HTTPS configured:

1. ❌ Refresh token cookies will not be sent to the server
2. ❌ Token refresh will fail with 401 MISSING_REFRESH_TOKEN errors
3. ❌ Users will be forced to re-login constantly
4. ❌ Authentication flow is broken in production

**This is not optional - HTTPS is required for the authentication system to function.**

---

## Architecture

### Current State (Development)

```
[Browser] <--HTTP--> [FastAPI :8000]
          (unencrypted, localhost only)
```

### Target State (Production)

```
[Browser] <--HTTPS--> [Nginx :443] <--HTTP--> [FastAPI :8000]
          (encrypted)   (Reverse Proxy,      (localhost only)
                         SSL Termination)
```

### Components

1. **Let's Encrypt:** Free automated SSL certificate authority
2. **Certbot:** Tool for obtaining and renewing Let's Encrypt certificates
3. **Nginx:** Reverse proxy handling SSL termination and HTTP→HTTPS redirect
4. **FastAPI:** Application server running on localhost (no public exposure)

---

## SSL/TLS Certificate Setup

### Option A: Let's Encrypt (Recommended for Production)

Let's Encrypt provides free, automated, trusted SSL certificates. Certificates are valid for 90 days and auto-renew.

#### Prerequisites

- Public domain name (e.g., `api.todo-app.com`)
- DNS A record pointing to your server's public IP
- Port 80 and 443 open in firewall
- Root/sudo access to server

#### Installation (Ubuntu/Debian)

```bash
# Update package list
sudo apt update

# Install Certbot and Nginx plugin
sudo apt install certbot python3-certbot-nginx -y

# Verify installation
certbot --version
```

#### Installation (CentOS/RHEL)

```bash
# Enable EPEL repository
sudo yum install epel-release -y

# Install Certbot and Nginx plugin
sudo yum install certbot python3-certbot-nginx -y

# Verify installation
certbot --version
```

#### Obtaining Certificate

```bash
# Stop Nginx if running (certbot needs port 80)
sudo systemctl stop nginx

# Obtain certificate (standalone mode)
sudo certbot certonly --standalone \
  -d api.todo-app.com \
  -m admin@todo-app.com \
  --agree-tos \
  --non-interactive

# Certificate files will be created at:
# - Certificate: /etc/letsencrypt/live/api.todo-app.com/fullchain.pem
# - Private Key: /etc/letsencrypt/live/api.todo-app.com/privkey.pem
```

#### Auto-Renewal Setup

Let's Encrypt certificates expire after 90 days. Set up automatic renewal:

```bash
# Test renewal process (dry run)
sudo certbot renew --dry-run

# Create renewal cron job (runs twice daily)
sudo crontab -e

# Add this line:
0 0,12 * * * certbot renew --quiet --post-hook "systemctl reload nginx"
```

**Alternative:** Certbot installs a systemd timer by default:

```bash
# Check timer status
sudo systemctl status certbot.timer

# Enable timer if not enabled
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

---

### Option B: Self-Signed Certificate (Development/Testing Only)

⚠️ **WARNING:** Self-signed certificates will trigger browser warnings and should **NEVER** be used in production.

```bash
# Create certificate directory
sudo mkdir -p /etc/nginx/ssl

# Generate self-signed certificate (valid for 365 days)
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/selfsigned.key \
  -out /etc/nginx/ssl/selfsigned.crt \
  -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"

# Generate Diffie-Hellman parameters (takes a few minutes)
sudo openssl dhparam -out /etc/nginx/ssl/dhparam.pem 2048
```

---

### Option C: Commercial Certificate (Enterprise)

If your organization uses commercial certificates (DigiCert, GlobalSign, etc.):

1. Generate Certificate Signing Request (CSR):
   ```bash
   openssl req -new -newkey rsa:2048 -nodes \
     -keyout /etc/nginx/ssl/api.todo-app.com.key \
     -out /etc/nginx/ssl/api.todo-app.com.csr
   ```

2. Submit CSR to certificate authority
3. Download certificate bundle (certificate + intermediate certificates)
4. Install on server:
   ```bash
   sudo cp api.todo-app.com.crt /etc/nginx/ssl/
   sudo cp api.todo-app.com.key /etc/nginx/ssl/
   sudo chmod 600 /etc/nginx/ssl/api.todo-app.com.key
   ```

---

## Nginx Configuration

### Complete Production Configuration

Create `/etc/nginx/sites-available/todo-api`:

```nginx
# HTTP Server - Redirect all traffic to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name api.todo-app.com;

    # Allow Let's Encrypt ACME challenges
    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    # Redirect all other HTTP traffic to HTTPS
    location / {
        return 301 https://$host$request_uri;
    }
}

# HTTPS Server - Main application
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name api.todo-app.com;

    # SSL Certificate Configuration
    ssl_certificate /etc/letsencrypt/live/api.todo-app.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.todo-app.com/privkey.pem;

    # SSL Protocol and Cipher Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers off;

    # SSL Session Configuration
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_session_tickets off;

    # Diffie-Hellman Parameters (for TLS 1.2)
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # OCSP Stapling (performance optimization)
    ssl_stapling on;
    ssl_stapling_verify on;
    ssl_trusted_certificate /etc/letsencrypt/live/api.todo-app.com/chain.pem;
    resolver 8.8.8.8 8.8.4.4 valid=300s;
    resolver_timeout 5s;

    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Logging
    access_log /var/log/nginx/todo-api-access.log;
    error_log /var/log/nginx/todo-api-error.log;

    # Client Upload Limits
    client_max_body_size 10M;

    # Proxy Configuration to FastAPI
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;

        # Proxy Headers
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;

        # WebSocket Support (if needed later)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Disable buffering for Server-Sent Events (if used)
        proxy_buffering off;
    }

    # Health Check Endpoint (no auth required)
    location /health {
        proxy_pass http://127.0.0.1:8000/health;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        access_log off;
    }

    # Static Files (if frontend served by Nginx)
    # location /static {
    #     alias /var/www/todo-app/static;
    #     expires 30d;
    #     add_header Cache-Control "public, immutable";
    # }
}
```

### Configuration for Self-Signed Certificate (Testing)

If using self-signed certificate from Option B, modify SSL certificate paths:

```nginx
# Replace these lines:
ssl_certificate /etc/letsencrypt/live/api.todo-app.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/api.todo-app.com/privkey.pem;
ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

# With these:
ssl_certificate /etc/nginx/ssl/selfsigned.crt;
ssl_certificate_key /etc/nginx/ssl/selfsigned.key;
ssl_dhparam /etc/nginx/ssl/dhparam.pem;

# Remove OCSP stapling lines (not applicable for self-signed)
```

### Enable Configuration

```bash
# Test Nginx configuration syntax
sudo nginx -t

# Create symbolic link to enable site
sudo ln -s /etc/nginx/sites-available/todo-api /etc/nginx/sites-enabled/

# Remove default site if exists
sudo rm /etc/nginx/sites-enabled/default

# Restart Nginx
sudo systemctl restart nginx

# Enable Nginx to start on boot
sudo systemctl enable nginx

# Check status
sudo systemctl status nginx
```

---

## Application Configuration

### FastAPI Configuration

The FastAPI application should be configured to work behind the Nginx reverse proxy.

#### Update `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # ... existing settings ...
    
    # HTTPS Configuration
    HTTPS_ONLY: bool = True  # Set to True in production
    SECURE_COOKIES: bool = True  # Already set for Story 4
    ALLOWED_HOSTS: List[str] = ["api.todo-app.com", "localhost"]
    
    # Proxy Configuration
    FORWARDED_ALLOW_IPS: str = "127.0.0.1"  # Trust Nginx proxy
    
    class Config:
        env_file = ".env"
```

#### Update `backend/app/main.py`:

```python
from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(
    title="TODO API",
    # ... other config ...
)

# Trust proxy headers (X-Forwarded-Proto, X-Forwarded-For, etc.)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS
)

# Optional: Add middleware to enforce HTTPS in application layer
@app.middleware("http")
async def enforce_https(request: Request, call_next):
    """
    Enforce HTTPS by checking X-Forwarded-Proto header.
    Nginx sets this header to indicate original protocol.
    """
    if settings.HTTPS_ONLY:
        forwarded_proto = request.headers.get("x-forwarded-proto")
        if forwarded_proto != "https":
            # In production, this should never happen (Nginx redirects)
            # But adds defense-in-depth
            return Response(
                content="HTTPS Required",
                status_code=426,  # Upgrade Required
                headers={"Upgrade": "TLS/1.2, HTTP/1.1"}
            )
    
    response = await call_next(request)
    return response
```

### Environment Variables

Update `.env` file for production:

```bash
# HTTPS Configuration
HTTPS_ONLY=true
SECURE_COOKIES=true
ALLOWED_HOSTS=api.todo-app.com,localhost

# Proxy Configuration
FORWARDED_ALLOW_IPS=127.0.0.1
```

### Systemd Service Configuration

Ensure FastAPI runs on localhost only (not publicly exposed):

#### `/etc/systemd/system/todo-api.service`:

```ini
[Unit]
Description=TODO FastAPI Application
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/todo-app/backend
Environment="PATH=/opt/todo-app/venv/bin"
ExecStart=/opt/todo-app/venv/bin/gunicorn \
    --bind 127.0.0.1:8000 \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout 60 \
    --access-logfile /var/log/todo-api/access.log \
    --error-logfile /var/log/todo-api/error.log \
    app.main:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Key Point:** `--bind 127.0.0.1:8000` ensures FastAPI only listens on localhost, not publicly accessible.

```bash
# Reload systemd
sudo systemctl daemon-reload

# Start service
sudo systemctl start todo-api

# Enable on boot
sudo systemctl enable todo-api

# Check status
sudo systemctl status todo-api
```

---

## HSTS Configuration

### What is HSTS?

HTTP Strict Transport Security (HSTS) tells browsers to **ONLY** connect via HTTPS, even if user types `http://` in address bar.

### HSTS Header Breakdown

```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
```

- **max-age=31536000:** Browser remembers for 1 year (31,536,000 seconds)
- **includeSubDomains:** Apply to all subdomains (api.*, www.*, etc.)
- **preload:** Eligible for browser preload list (built-in HTTPS enforcement)
- **always:** Send header even on error pages

### HSTS Preload List

For maximum security, submit your domain to the HSTS preload list:

1. **Requirements:**
   - Valid SSL certificate
   - HTTPS on all subdomains
   - HSTS header with `max-age >= 31536000` and `preload` directive
   - Redirect HTTP to HTTPS on base domain

2. **Submission:**
   - Visit https://hstspreload.org/
   - Enter your domain
   - Check requirements
   - Submit for inclusion

3. **Impact:**
   - Browsers will **NEVER** connect via HTTP, even on first visit
   - Hardcoded into Chrome, Firefox, Safari, Edge
   - Takes 6-12 weeks for inclusion
   - Difficult to remove (requires resubmission and waiting period)

⚠️ **Warning:** Only submit to preload list after testing thoroughly. Removal is slow and difficult.

### Testing HSTS

```bash
# Check HSTS header
curl -I https://api.todo-app.com

# Should see:
# strict-transport-security: max-age=31536000; includeSubDomains; preload

# Test in browser developer tools
# 1. Open browser DevTools (F12)
# 2. Navigate to Network tab
# 3. Visit https://api.todo-app.com
# 4. Click on request
# 5. Check Response Headers for "strict-transport-security"
```

---

## Testing & Validation

### Pre-Deployment Testing

#### 1. SSL Certificate Validation

```bash
# Check certificate expiration
echo | openssl s_client -servername api.todo-app.com -connect api.todo-app.com:443 2>/dev/null | openssl x509 -noout -dates

# Check certificate chain
echo | openssl s_client -servername api.todo-app.com -connect api.todo-app.com:443 2>/dev/null | openssl x509 -noout -text

# Verify certificate matches private key
diff <(openssl x509 -in /etc/letsencrypt/live/api.todo-app.com/fullchain.pem -pubkey -noout) \
     <(openssl rsa -in /etc/letsencrypt/live/api.todo-app.com/privkey.pem -pubout 2>/dev/null)
```

#### 2. TLS Configuration Testing

```bash
# Test TLS protocols
nmap --script ssl-enum-ciphers -p 443 api.todo-app.com

# Test with OpenSSL
openssl s_client -connect api.todo-app.com:443 -tls1_2
openssl s_client -connect api.todo-app.com:443 -tls1_3

# Should FAIL (protocols disabled):
openssl s_client -connect api.todo-app.com:443 -tls1
openssl s_client -connect api.todo-app.com:443 -tls1_1
```

#### 3. HTTP to HTTPS Redirect Testing

```bash
# Test redirect
curl -I http://api.todo-app.com

# Should return:
# HTTP/1.1 301 Moved Permanently
# Location: https://api.todo-app.com/

# Test with specific path
curl -I http://api.todo-app.com/api/v1/users

# Should redirect to:
# Location: https://api.todo-app.com/api/v1/users
```

#### 4. API Endpoint Testing

```bash
# Test health endpoint over HTTPS
curl https://api.todo-app.com/health

# Test login with HTTPS (should set cookie)
curl -X POST https://api.todo-app.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test@example.com","password":"password123"}' \
  -c cookies.txt -v

# Check for Set-Cookie header with Secure flag:
# Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=strict

# Test token refresh with cookie
curl -X POST https://api.todo-app.com/api/v1/auth/refresh \
  -b cookies.txt -v

# Should return new access token and refresh cookie
```

#### 5. Security Headers Validation

```bash
# Check all security headers
curl -I https://api.todo-app.com

# Expected headers:
# strict-transport-security: max-age=31536000; includeSubDomains; preload
# x-frame-options: DENY
# x-content-type-options: nosniff
# x-xss-protection: 1; mode=block
# referrer-policy: strict-origin-when-cross-origin
```

### Online Testing Tools

#### SSL Labs (Comprehensive TLS Testing)

1. Visit https://www.ssllabs.com/ssltest/
2. Enter your domain: `api.todo-app.com`
3. Click "Submit"
4. Wait 2-3 minutes for analysis

**Target Grade: A or A+**

**Common Issues:**
- Grade B: Weak cipher suites enabled
- Grade C: TLS 1.0/1.1 enabled
- Grade F: Certificate expired, self-signed, or mismatched

#### Security Headers (Header Analysis)

1. Visit https://securityheaders.com/
2. Enter your domain: `https://api.todo-app.com`
3. Click "Scan"

**Target Grade: A or A+**

#### Mozilla Observatory (Holistic Security Scan)

1. Visit https://observatory.mozilla.org/
2. Enter your domain: `api.todo-app.com`
3. Click "Scan"

**Target Score: 90+ / 100**

### Automated Testing Script

Create `scripts/test_https.sh`:

```bash
#!/bin/bash

DOMAIN="api.todo-app.com"
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo "Testing HTTPS Configuration for $DOMAIN"
echo "========================================"

# Test 1: HTTP Redirect
echo -n "Test 1: HTTP to HTTPS redirect... "
REDIRECT=$(curl -s -o /dev/null -w "%{http_code}" -L http://$DOMAIN)
if [ "$REDIRECT" == "200" ]; then
    echo -e "${GREEN}PASS${NC}"
else
    echo -e "${RED}FAIL (HTTP code: $REDIRECT)${NC}"
fi

# Test 2: HTTPS Accessible
echo -n "Test 2: HTTPS accessible... "
HTTPS_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://$DOMAIN/health)
if [ "$HTTPS_CODE" == "200" ]; then
    echo -e "${GREEN}PASS${NC}"
else
    echo -e "${RED}FAIL (HTTP code: $HTTPS_CODE)${NC}"
fi

# Test 3: HSTS Header
echo -n "Test 3: HSTS header present... "
HSTS=$(curl -s -I https://$DOMAIN | grep -i "strict-transport-security")
if [ ! -z "$HSTS" ]; then
    echo -e "${GREEN}PASS${NC}"
    echo "       $HSTS"
else
    echo -e "${RED}FAIL${NC}"
fi

# Test 4: Secure Cookie Flag
echo -n "Test 4: Secure cookie flag... "
COOKIE=$(curl -s -X POST https://$DOMAIN/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username":"test@example.com","password":"password123"}' \
    -c - | grep -i "secure")
if [ ! -z "$COOKIE" ]; then
    echo -e "${GREEN}PASS${NC}"
else
    echo -e "${RED}FAIL${NC}"
fi

# Test 5: TLS Version
echo -n "Test 5: TLS 1.2+ enforced... "
TLS12=$(echo | openssl s_client -connect $DOMAIN:443 -tls1_2 2>&1 | grep "Protocol" | grep "TLSv1.2\|TLSv1.3")
TLS10=$(echo | openssl s_client -connect $DOMAIN:443 -tls1 2>&1 | grep "handshake failure")
if [ ! -z "$TLS12" ] && [ ! -z "$TLS10" ]; then
    echo -e "${GREEN}PASS${NC}"
    echo "       $TLS12"
else
    echo -e "${RED}FAIL${NC}"
fi

echo ""
echo "Testing complete!"
```

Make executable and run:

```bash
chmod +x scripts/test_https.sh
./scripts/test_https.sh
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] Domain DNS configured (A record pointing to server)
- [ ] Firewall rules allow ports 80 and 443
- [ ] Server has public IP address
- [ ] Certbot installed and working
- [ ] Nginx installed and configured
- [ ] FastAPI application running on localhost:8000
- [ ] `.env` file updated with production settings

### Certificate Setup

- [ ] SSL certificate obtained (Let's Encrypt or commercial)
- [ ] Certificate files readable by Nginx user (`sudo chown root:root`, `chmod 644 cert, 600 key`)
- [ ] Certificate expiration monitoring configured
- [ ] Auto-renewal configured (cron or systemd timer)
- [ ] Test renewal with `sudo certbot renew --dry-run`

### Nginx Configuration

- [ ] Nginx configuration file created in `/etc/nginx/sites-available/`
- [ ] Symbolic link created in `/etc/nginx/sites-enabled/`
- [ ] Configuration syntax validated with `sudo nginx -t`
- [ ] HTTP to HTTPS redirect configured
- [ ] TLS 1.2/1.3 only enabled
- [ ] Strong cipher suites configured
- [ ] HSTS header configured with appropriate max-age
- [ ] Additional security headers added
- [ ] Proxy headers configured (X-Forwarded-*)
- [ ] Client max body size set appropriately
- [ ] Logging configured

### Application Configuration

- [ ] `HTTPS_ONLY=true` in environment variables
- [ ] `SECURE_COOKIES=true` in environment variables
- [ ] `ALLOWED_HOSTS` configured with production domain
- [ ] FastAPI bound to localhost only (127.0.0.1:8000)
- [ ] Trusted host middleware configured
- [ ] Application logs rotated (logrotate)

### Testing

- [ ] HTTP redirects to HTTPS (all paths)
- [ ] HTTPS endpoint accessible
- [ ] SSL certificate valid and trusted
- [ ] HSTS header present
- [ ] Security headers present (X-Frame-Options, etc.)
- [ ] Login returns Secure cookie
- [ ] Token refresh works with cookie
- [ ] API endpoints functional over HTTPS
- [ ] SSL Labs scan returns A or A+ grade
- [ ] Security Headers scan returns A or A+ grade
- [ ] No mixed content warnings in browser

### Monitoring

- [ ] SSL certificate expiration monitoring (alert at 30 days)
- [ ] Nginx access logs monitored
- [ ] Nginx error logs monitored
- [ ] Application logs monitored
- [ ] HTTP 426 errors monitored (HTTPS enforcement)
- [ ] Failed SSL handshakes monitored

### Documentation

- [ ] Update README with HTTPS URL
- [ ] Update API documentation with HTTPS endpoint
- [ ] Document certificate renewal process
- [ ] Document rollback procedure
- [ ] Update frontend configuration to use HTTPS API endpoint

---

## Monitoring & Maintenance

### Certificate Expiration Monitoring

#### Option 1: Certbot Expiration Emails

Let's Encrypt sends expiration emails to the address specified during certificate creation.

#### Option 2: Custom Monitoring Script

Create `/usr/local/bin/check-ssl-expiry.sh`:

```bash
#!/bin/bash

DOMAIN="api.todo-app.com"
ALERT_DAYS=30
EMAIL="admin@todo-app.com"

# Get certificate expiration date
EXPIRY_DATE=$(echo | openssl s_client -servername $DOMAIN -connect $DOMAIN:443 2>/dev/null | openssl x509 -noout -enddate | cut -d= -f2)
EXPIRY_EPOCH=$(date -d "$EXPIRY_DATE" +%s)
NOW_EPOCH=$(date +%s)
DAYS_UNTIL_EXPIRY=$(( ($EXPIRY_EPOCH - $NOW_EPOCH) / 86400 ))

if [ $DAYS_UNTIL_EXPIRY -lt $ALERT_DAYS ]; then
    echo "SSL certificate for $DOMAIN expires in $DAYS_UNTIL_EXPIRY days!" | \
        mail -s "SSL Certificate Expiring Soon" $EMAIL
fi
```

Add to crontab (runs daily at 9am):

```bash
0 9 * * * /usr/local/bin/check-ssl-expiry.sh
```

#### Option 3: Monitoring Services

- **UptimeRobot:** Free SSL certificate monitoring (https://uptimerobot.com/)
- **Pingdom:** Comprehensive monitoring including SSL
- **StatusCake:** Free tier with SSL monitoring

### Log Monitoring

#### Nginx Access Logs

```bash
# View recent access logs
sudo tail -f /var/log/nginx/todo-api-access.log

# Count requests by status code
awk '{print $9}' /var/log/nginx/todo-api-access.log | sort | uniq -c | sort -rn

# Find slow requests (>5 seconds)
awk '$NF > 5' /var/log/nginx/todo-api-access.log
```

#### Nginx Error Logs

```bash
# View recent errors
sudo tail -f /var/log/nginx/todo-api-error.log

# Find SSL errors
grep -i "ssl" /var/log/nginx/todo-api-error.log

# Find proxy errors
grep -i "upstream" /var/log/nginx/todo-api-error.log
```

#### Application Logs

```bash
# View FastAPI logs
sudo journalctl -u todo-api -f

# Find authentication errors
sudo journalctl -u todo-api | grep -i "401\|403"

# Find server errors
sudo journalctl -u todo-api | grep -i "500\|error"
```

### Performance Monitoring

#### SSL Handshake Performance

```bash
# Measure SSL handshake time
time openssl s_client -connect api.todo-app.com:443 < /dev/null

# Should be under 200ms for good performance
```

#### Request Latency

Add to Nginx access log format:

```nginx
log_format detailed '$remote_addr - $remote_user [$time_local] '
                    '"$request" $status $body_bytes_sent '
                    '"$http_referer" "$http_user_agent" '
                    'rt=$request_time uct="$upstream_connect_time" '
                    'uht="$upstream_header_time" urt="$upstream_response_time"';

access_log /var/log/nginx/todo-api-access.log detailed;
```

Analyze:

```bash
# Average response time
awk '{print $NF}' /var/log/nginx/todo-api-access.log | awk -F'=' '{sum+=$2; count++} END {print sum/count}'

# 95th percentile response time
awk '{print $NF}' /var/log/nginx/todo-api-access.log | awk -F'=' '{print $2}' | sort -n | awk 'BEGIN{c=0} {total[c]=$1; c++} END{print total[int(c*0.95)]}'
```

### Maintenance Tasks

#### Monthly

- [ ] Review SSL Labs scan results
- [ ] Review security headers scan
- [ ] Check certificate expiration (should auto-renew)
- [ ] Review Nginx error logs for patterns
- [ ] Check disk space for logs

#### Quarterly

- [ ] Review and update cipher suite configuration
- [ ] Review TLS protocol versions (new versions available?)
- [ ] Update Nginx to latest stable version
- [ ] Review and optimize Nginx configuration
- [ ] Test disaster recovery procedure

#### Annually

- [ ] Review HSTS max-age setting
- [ ] Consider HSTS preload submission (if not already done)
- [ ] Review certificate authority options
- [ ] Audit security configuration against current best practices

---

## Troubleshooting

### Common Issues

#### Issue 1: Certificate Not Trusted

**Symptom:** Browser shows "Your connection is not private" or similar warning.

**Causes:**
- Self-signed certificate in production
- Expired certificate
- Certificate chain incomplete
- Server name doesn't match certificate

**Solutions:**

```bash
# Check certificate validity
echo | openssl s_client -servername api.todo-app.com -connect api.todo-app.com:443 2>/dev/null | openssl x509 -noout -text

# Check certificate chain
echo | openssl s_client -servername api.todo-app.com -connect api.todo-app.com:443 -showcerts

# Ensure fullchain.pem is used (not cert.pem alone)
# In Nginx config:
ssl_certificate /etc/letsencrypt/live/api.todo-app.com/fullchain.pem;  # Correct
# NOT:
ssl_certificate /etc/letsencrypt/live/api.todo-app.com/cert.pem;  # Wrong
```

---

#### Issue 2: Redirect Loop (HTTP ↔ HTTPS)

**Symptom:** Browser shows "Too many redirects" error.

**Causes:**
- Nginx redirecting HTTPS to HTTP
- Application enforcing HTTP when behind HTTPS proxy
- Cloudflare "Flexible SSL" mode with application enforcing HTTPS

**Solutions:**

```bash
# Check Nginx logs
sudo tail -50 /var/log/nginx/todo-api-access.log | grep "301\|302"

# Verify redirect configuration in Nginx
# HTTP server should redirect to HTTPS:
location / {
    return 301 https://$host$request_uri;  # Correct
}

# HTTPS server should proxy to application (no redirect):
location / {
    proxy_pass http://127.0.0.1:8000;  # Correct - no redirect
}

# Check X-Forwarded-Proto header is set
# In HTTPS server block:
proxy_set_header X-Forwarded-Proto $scheme;  # Must be present
```

---

#### Issue 3: Cookies Not Being Set

**Symptom:** Login succeeds but refresh token cookie not present.

**Causes:**
- Secure flag on cookie but connection is HTTP
- Domain mismatch (cookie domain doesn't match request domain)
- SameSite=strict blocking cookie on cross-origin requests

**Solutions:**

```bash
# Verify HTTPS is actually being used
curl -v https://api.todo-app.com/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"username":"test@example.com","password":"password123"}'

# Check for Set-Cookie header with Secure flag
# Should see:
# Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=strict

# If testing locally with self-signed cert:
# Secure cookies require HTTPS - use --insecure flag:
curl -v --insecure https://localhost/api/v1/auth/login ...

# Check application logs for cookie setting
sudo journalctl -u todo-api | grep -i "cookie"
```

---

#### Issue 4: Mixed Content Warnings

**Symptom:** Frontend loads over HTTPS but makes HTTP API requests.

**Causes:**
- Frontend hardcoded with HTTP API URL
- Environment variable not updated
- Relative URLs not working correctly

**Solutions:**

```javascript
// Frontend configuration - WRONG:
const API_URL = "http://api.todo-app.com";  // HTTP - wrong!

// CORRECT options:

// Option 1: HTTPS URL
const API_URL = "https://api.todo-app.com";

// Option 2: Protocol-relative URL (inherits page protocol)
const API_URL = "//api.todo-app.com";

// Option 3: Relative URL (same domain)
const API_URL = "/api/v1";

// Update environment variables
// .env.production
VITE_API_URL=https://api.todo-app.com
```

---

#### Issue 5: SSL Handshake Failures

**Symptom:** `curl` or browser can't establish SSL connection.

**Causes:**
- Firewall blocking port 443
- Weak SSL protocols/ciphers
- Certificate/key mismatch

**Solutions:**

```bash
# Test port 443 accessibility
telnet api.todo-app.com 443

# Test SSL handshake
openssl s_client -connect api.todo-app.com:443 -servername api.todo-app.com

# Check for errors in output:
# - "certificate verify failed" = cert issue
# - "handshake failure" = protocol/cipher mismatch
# - "Connection refused" = firewall/port issue

# Verify firewall rules (Ubuntu/Debian)
sudo ufw status
sudo ufw allow 443/tcp

# Verify firewall rules (CentOS/RHEL)
sudo firewall-cmd --list-all
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload

# Check Nginx is listening on 443
sudo netstat -tlnp | grep :443
# Should show:
# tcp  0  0 0.0.0.0:443  0.0.0.0:*  LISTEN  1234/nginx
```

---

#### Issue 6: Auto-Renewal Failing

**Symptom:** Certificate expires, Certbot renewal fails.

**Causes:**
- Port 80 blocked during renewal
- Nginx not reloading after renewal
- DNS changes since initial certificate creation

**Solutions:**

```bash
# Test renewal manually (dry run)
sudo certbot renew --dry-run

# Check renewal logs
sudo cat /var/log/letsencrypt/letsencrypt.log

# Common fix: Ensure .well-known is accessible
# In Nginx HTTP server block:
location /.well-known/acme-challenge/ {
    root /var/www/html;
}

# Create directory if missing
sudo mkdir -p /var/www/html/.well-known/acme-challenge

# Test ACME challenge access
curl http://api.todo-app.com/.well-known/acme-challenge/test

# Manual renewal (if auto-renewal fails)
sudo certbot renew --force-renewal

# Reload Nginx after renewal
sudo systemctl reload nginx
```

---

#### Issue 7: Performance Degradation

**Symptom:** Slow response times after enabling HTTPS.

**Causes:**
- SSL session cache not configured
- OCSP stapling not working
- Weak Diffie-Hellman parameters

**Solutions:**

```nginx
# Optimize SSL performance in Nginx config:

# 1. Enable session cache (reduces handshake overhead)
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 10m;

# 2. Enable OCSP stapling (faster certificate validation)
ssl_stapling on;
ssl_stapling_verify on;

# 3. Use strong DH parameters (2048-bit minimum)
ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

# 4. Enable HTTP/2 (parallel requests)
listen 443 ssl http2;

# 5. Enable connection keep-alive
keepalive_timeout 65;
keepalive_requests 100;
```

---

### Emergency Rollback Procedure

If HTTPS implementation causes critical issues:

#### 1. Disable HTTPS Enforcement (Quick Fix)

```bash
# Remove Nginx configuration
sudo rm /etc/nginx/sites-enabled/todo-api

# Restore direct FastAPI access (TEMPORARY - INSECURE)
# In FastAPI service, bind to public interface:
# Change --bind 127.0.0.1:8000 to --bind 0.0.0.0:8000

sudo systemctl restart todo-api

# Update firewall to allow port 8000
sudo ufw allow 8000/tcp

# Frontend can now access http://api.todo-app.com:8000
```

⚠️ **WARNING:** This is a temporary emergency measure. Restore HTTPS as soon as possible.

#### 2. Rollback to HTTP-Only Nginx

```bash
# Create temporary HTTP-only Nginx config
sudo tee /etc/nginx/sites-available/todo-api-http << 'EOF'
server {
    listen 80;
    server_name api.todo-app.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF

# Enable HTTP-only config
sudo ln -sf /etc/nginx/sites-available/todo-api-http /etc/nginx/sites-enabled/todo-api
sudo nginx -t
sudo systemctl reload nginx

# Update application to disable secure cookies (TEMPORARY)
# In .env:
HTTPS_ONLY=false
SECURE_COOKIES=false

sudo systemctl restart todo-api
```

#### 3. Post-Rollback Analysis

```bash
# Collect logs for analysis
sudo journalctl -u nginx --since "1 hour ago" > nginx-rollback.log
sudo journalctl -u todo-api --since "1 hour ago" > app-rollback.log

# Review errors
grep -i "error\|fail\|ssl" nginx-rollback.log app-rollback.log

# Test basic functionality
curl http://api.todo-app.com/health
```

---

## Appendix

### SSL/TLS Terminology

- **SSL (Secure Sockets Layer):** Deprecated predecessor to TLS
- **TLS (Transport Layer Security):** Modern encryption protocol (TLS 1.2/1.3)
- **Certificate:** Digital document proving server identity
- **Private Key:** Secret key used for encryption (never share!)
- **Certificate Chain:** Root CA → Intermediate CA → Server Certificate
- **OCSP (Online Certificate Status Protocol):** Real-time certificate validation
- **OCSP Stapling:** Server caches OCSP response (performance optimization)
- **SNI (Server Name Indication):** Multiple certificates on one IP
- **Cipher Suite:** Encryption algorithms used for connection

### Recommended Resources

- **Mozilla SSL Configuration Generator:** https://ssl-config.mozilla.org/
- **SSL Labs Best Practices:** https://github.com/ssllabs/research/wiki/SSL-and-TLS-Deployment-Best-Practices
- **Let's Encrypt Documentation:** https://letsencrypt.org/docs/
- **OWASP Transport Layer Protection Cheat Sheet:** https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html
- **Nginx SSL Termination:** https://nginx.org/en/docs/http/configuring_https_servers.html

### Contact & Support

For issues with this deployment guide:

1. Check troubleshooting section above
2. Review Nginx and application logs
3. Test with automated testing script
4. Contact DevOps team with log excerpts and error messages

---

**Document Version:** 1.0  
**Last Updated:** October 10, 2025  
**Author:** Backend Development Team  
**Related Stories:** Story 4 (HttpOnly Cookies), Story 6 (HTTPS Enforcement)
