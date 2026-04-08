# Nginx Reverse Proxy — External Access Setup
**Dolce Food | SAP Business One Web Client**
**External Domain:** `sysops727.dolcefood.com`
**Completed:** April 8, 2026
**Result:** SAP B1 Web Client fully accessible at `https://sysops727.dolcefood.com` ✅

---

## Overview

This document covers the complete process of making SAP Business One Web Client accessible externally via a custom domain using nginx as a reverse proxy. It includes every command, every config change, every issue encountered and how it was resolved — written so anyone can repeat this from scratch.

---

## Architecture (Final State)

```
Internet / External User
        │
        ▼
sysops727.dolcefood.com  →  107.22.245.212 (AWS Elastic IP)
        │
        ├── :8443  →  nginx  ──────────────────────────────────────────┐
        │                    → /sld/*          → SLD    172.31.91.202:40000
        │                    → /auth/*         → Keycloak 172.31.91.202:40020
        │                    → /ControlCenter  → nginx html/ControlCenter
        │                    → /Enablement     → Analytics 172.31.91.202:40000
        │                    → /ExtensionManager → SLD  172.31.91.202:40000
        │                    → /mobileservice  → Mobile  172.31.91.202:40000
        │
        └── :443   →  nginx  → WebClient  →  127.0.0.1:8444 (gate.jar)
```

**Key point:** nginx sits on ports 443 and 8443 externally. All SAP services remain on their original internal ports. WebClient was moved from `*:443` to `127.0.0.1:8444` to free up port 443 for nginx.

---

## Prerequisites

Before starting, the following must be in place:

| Requirement | Details |
|-------------|---------|
| SAP B1 server running | All services healthy (HANA, Keycloak, SLD, WebClient, Service Layer) |
| Domain name | `sysops727.dolcefood.com` registered and DNS A record pointing to `107.22.245.212` |
| AWS Security Group | Port `443` open (already was), port `8443` open (added during this process) |
| SSH access to Linux server | `ssh -i "Technical/sap-dev.pem" ec2-user@107.22.245.212` |
| SAP B1 Control Center access | `https://172.31.91.202:40000/ControlCenter/` from Windows machine |

---

## Server Details

| Detail | Value |
|--------|-------|
| Linux server private IP | `172.31.91.202` |
| Linux server public IP | `107.22.245.212` |
| External domain | `sysops727.dolcefood.com` |
| OS | SUSE Linux Enterprise Server 15 SP5 |
| nginx install path | `/usr/local/nginx/` |
| nginx binary | `/usr/local/nginx/sbin/nginx` |
| nginx config | `/usr/local/nginx/conf/` |
| SSL cert path | `/usr/local/nginx/cert/` |
| SAP B1 install path | `/usr/sap/SAPBusinessOne/` |
| WebClient path | `/usr/sap/SAPBusinessOne/WebClient/` |
| Keycloak config | `/usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf` |

---

## Internal Service Ports (Before & After)

| Service | Before | After | Notes |
|---------|--------|-------|-------|
| SLD / Tomcat | `172.31.91.202:40000` | Unchanged | nginx proxies external :8443 → :40000 |
| Keycloak | `172.31.91.202:40020` | Unchanged | nginx proxies external :8443/auth → :40020 |
| WebClient (gate.jar) | `*:443` | `127.0.0.1:8444` | Moved to free port 443 for nginx |
| nginx (WebClient) | — | `*:443` | New — proxies to WebClient:8444 |
| nginx (SLD/Auth) | — | `*:8443` | New — proxies to SLD and Keycloak |
| Service Layer | `*:50000–50004` | Unchanged | Not exposed externally |
| HANA | `172.31.91.202:30013` | Unchanged | Not exposed externally |

---

## Rollback Plan

**If anything goes wrong at any step, here is how to revert:**

| What was changed | Rollback command / action |
|-----------------|--------------------------|
| WebClient port (env.sh) | `sudo cp /usr/sap/SAPBusinessOne/WebClient/env.sh.bak.20260408 /usr/sap/SAPBusinessOne/WebClient/env.sh && sudo systemctl restart webclient` |
| Keycloak hostname (sapb1.conf) | `sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf.bak.20260408 /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf && sudo systemctl restart sapb1servertools-authentication` |
| SLD Auth/SLD addresses | In Control Center → Security tab → Edit → restore `https://172.31.91.202:40020` and `https://172.31.91.202:40000` |
| SLD External Mapping | In Control Center → External Mapping tab → select mapping → Unregister |
| nginx | `sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s stop` |

**Safe order to revert:** SLD External Mapping → SLD Auth/SLD addresses → Keycloak conf → WebClient port → stop nginx

---

## Step 1 — DNS Setup

Add an A record in your DNS provider (GoDaddy in this case):

| Record Type | Name | Value | TTL |
|-------------|------|-------|-----|
| A | `sysops727` | `107.22.245.212` | 600 |

This creates `sysops727.dolcefood.com` → `107.22.245.212`.

**Verify DNS propagation:**
```bash
nslookup sysops727.dolcefood.com 8.8.8.8
# Expected: Address: 107.22.245.212
```

---

## Step 2 — AWS Security Group

Open port `8443` inbound in the AWS Security Group attached to the EC2 instance:

| Type | Protocol | Port | Source |
|------|----------|------|--------|
| Custom TCP | TCP | `8443` | `0.0.0.0/0` |

Port `443` should already be open. Port `22` must be open for SSH.

---

## Step 3 — SSL Certificate (Let's Encrypt via acme.sh)

We use **acme.sh** with manual DNS challenge. No open ports required.

### 3.1 Install acme.sh

```bash
curl https://get.acme.sh | sh -s email=admin@dolcefood.com
source ~/.bashrc
```

### 3.2 Request certificate

```bash
~/.acme.sh/acme.sh --issue --dns \
  -d sysops727.dolcefood.com \
  --yes-I-know-dns-manual-mode-enough-go-ahead-please
```

This outputs a TXT record value, for example:
```
Domain: '_acme-challenge.sysops727.dolcefood.com'
TXT value: 'Mqs9td0gzloAFb8e53EwDmS-ExkfLslLIMwLrGOeRcM'
```

### 3.3 Add TXT record in DNS provider

Add this record in GoDaddy (or Route 53):

| Type | Name | Value | TTL |
|------|------|-------|-----|
| TXT | `_acme-challenge.sysops727` | `Mqs9td0gzloAFb8e53EwDmS-ExkfLslLIMwLrGOeRcM` | 60 |

**Verify propagation before proceeding:**
```bash
nslookup -type=TXT _acme-challenge.sysops727.dolcefood.com 8.8.8.8
# Must show the TXT value before continuing
```

### 3.4 Complete certificate issuance

```bash
~/.acme.sh/acme.sh --renew \
  -d sysops727.dolcefood.com \
  --yes-I-know-dns-manual-mode-enough-go-ahead-please
```

**Certificate files are saved at:**
```
~/.acme.sh/sysops727.dolcefood.com_ecc/sysops727.dolcefood.com.cer   # domain cert
~/.acme.sh/sysops727.dolcefood.com_ecc/sysops727.dolcefood.com.key   # private key
~/.acme.sh/sysops727.dolcefood.com_ecc/fullchain.cer                  # full chain (use this for nginx)
~/.acme.sh/sysops727.dolcefood.com_ecc/ca.cer                         # intermediate CA
```

> **Note:** acme.sh uses ZeroSSL as default CA and issues an ECC certificate. Cert is valid 90 days. For renewal, re-run Step 3.2–3.4 with a new TXT record value.

---

## Step 4 — Install nginx

```bash
sudo zypper install -y nginx
```

nginx installs to `/usr/sbin/nginx` on SLES 15. We use a custom directory `/usr/local/nginx/` to keep SAP's nginx config separate from the system nginx.

---

## Step 5 — Prepare nginx Directory Structure

```bash
# Create directory layout
sudo mkdir -p /usr/local/nginx/conf
sudo mkdir -p /usr/local/nginx/cert
sudo mkdir -p /usr/local/nginx/html/ControlCenter
sudo mkdir -p /usr/local/nginx/logs
sudo mkdir -p /usr/local/nginx/sbin

# Copy nginx binary
sudo cp /usr/sbin/nginx /usr/local/nginx/sbin/nginx

# Copy SSL certificate files
sudo cp ~/.acme.sh/sysops727.dolcefood.com_ecc/fullchain.cer /usr/local/nginx/cert/server.cer
sudo cp ~/.acme.sh/sysops727.dolcefood.com_ecc/sysops727.dolcefood.com.key /usr/local/nginx/cert/server.key
sudo chmod 600 /usr/local/nginx/cert/server.key

# Copy system mime.types
sudo cp /etc/nginx/mime.types /usr/local/nginx/conf/mime.types

# Copy and extract SLDControlCenter.war
sudo cp /usr/sap/SAPBusinessOne/ServerTools/SLD/webapps/SLDControlCenter.war \
  /usr/local/nginx/html/ControlCenter/
cd /usr/local/nginx/html/ControlCenter/
sudo unzip -q SLDControlCenter.war
```

---

## Step 6 — Configure nginx

Three config files go into `/usr/local/nginx/conf/`. The SAP template files (`b1c_proxy_common.conf`, `b1c_proxy_common_ext.conf`) are copied as-is from the SAP-provided `nginx_conf OP.zip`.

### nginx.conf

```nginx
worker_processes  1;

events {
    worker_connections  1024;
}

http {
    include       mime.types;
    default_type  application/octet-stream;

    access_log off;
    server_tokens off;
    sendfile on;

    keepalive_timeout  15;
    keepalive_requests 100;

    proxy_connect_timeout 600;
    proxy_send_timeout 600;
    proxy_read_timeout 600;
    send_timeout 600;
    client_max_body_size 100m;

    ssl_certificate      ../cert/server.cer;
    ssl_certificate_key  ../cert/server.key;
    ssl_session_timeout  10m;
    ssl_session_cache    shared:WEB:10m;
    ssl_ciphers ECDHE-RSA-AES256-SHA384:AES256-SHA256:HIGH:!MD5:!aNULL:!EDH:!AESGCM;
    ssl_prefer_server_ciphers on;
    ssl_protocols TLSv1.2 TLSv1.3;

    proxy_busy_buffers_size 512k;
    proxy_buffers 4 512k;
    proxy_buffer_size 256k;
    proxy_headers_hash_max_size     51200;
    proxy_headers_hash_bucket_size  6400;

    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml text/javascript;
    gzip_comp_level 2;
    gzip_min_length 1000;

    server_names_hash_bucket_size 64;

    include b1c_extAddress.conf;
}
```

### b1c_extAddress.conf

This is the main file to edit for each deployment. Replace the upstream IPs and server_name with your values.

```nginx
#================== external access proxy configuration begins =========

# Component Configuration — single-box, all services on 172.31.91.202
upstream SLDService      { server 172.31.91.202:40000; }
upstream AnalyticService { server 172.31.91.202:40000; }
upstream MobileService   { server 172.31.91.202:40000; }
upstream B1as            { server 172.31.91.202:40020; }

# WebClient on internal port 8444 (moved off 443 to allow nginx to take 443)
upstream WebClient       { server 127.0.0.1:8444; }


# Server block — port 8443
# Handles: SLD, Auth (Keycloak), Analytics, Mobile, ExtensionManager
server {
    listen      8443 default ssl;
    server_name sysops727.dolcefood.com;

    location ~/sld/* {
        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;
        proxy_set_header HOST $host:$server_port;
        proxy_pass https://SLDService;
    }

    location /ControlCenter {
        root html;
    }

    location ~* ^(/Enablement|/IMCC|/sap|/DemandPlanning|/b1a-lib) {
        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;
        proxy_set_header HOST $host:$server_port;
        proxy_pass https://AnalyticService;
    }

    location ~* (/mobileservice|/mobileservice/.*) {
        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;
        proxy_set_header HOST $host:$server_port;
        proxy_pass https://MobileService;
    }

    set $serverhost $host:$server_port;
    if ($server_port = 443) {
        set $serverhost $host;
    }

    location ~* ^(/auth|/auth/.*) {
        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;
        proxy_set_header HOST $serverhost;
        proxy_pass https://B1as;
    }

    location ~* (/ExtensionManager|/ExtensionManager/.*) {
        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;
        proxy_set_header HOST $host:$server_port;
        proxy_pass https://SLDService;
    }

    location ~* \.(exe|sh)|\W(\.|~)\w+ { deny all; }

    location / {
        return 404;
    }
}


# Server block — port 443 (WebClient only)
server {
    listen 443 ssl;
    server_name sysops727.dolcefood.com;

    location ~* ^(/|/.*) {
        set $pass_access_scheme  $scheme;
        set $pass_server_port    $server_port;
        set $best_http_host      $http_host;
        set $pass_port           $pass_server_port;

        include b1c_proxy_common.conf;
        include b1c_proxy_common_ext.conf;

        proxy_pass https://WebClient;

        proxy_set_header HOST               $host:$server_port;
        proxy_set_header X-Forwarded-Host   $best_http_host;
        proxy_set_header X-Forwarded-Port   $pass_port;
        proxy_set_header X-Forwarded-Proto  $pass_access_scheme;
        proxy_set_header X-Forwarded-Scheme $pass_access_scheme;
    }
}

#================== external access proxy configuration ends =========
```

### b1c_proxy_common.conf (SAP template — no changes)
```nginx
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
```

### b1c_proxy_common_ext.conf (SAP template — no changes)
```nginx
proxy_set_header 'sap.b1.extAddress' 'true';
```

### Test and start nginx

```bash
# Test config syntax
sudo /usr/local/nginx/sbin/nginx -t -p /usr/local/nginx/ -c conf/nginx.conf

# Start nginx
sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -c conf/nginx.conf

# Verify ports
ss -tlnp | grep -E '(443|8443)'
# Should show: *:443 and *:8443 listening
```

---

## Step 7 — Move WebClient Off Port 443

WebClient currently binds to `*:443`. nginx needs port 443. We move WebClient to `8444`.

```bash
# Backup first — always
sudo cp /usr/sap/SAPBusinessOne/WebClient/env.sh \
  /usr/sap/SAPBusinessOne/WebClient/env.sh.bak.$(date +%Y%m%d)

# Change port
sudo sed -i 's/export WEBCLIENT_PORT=443/export WEBCLIENT_PORT=8444/' \
  /usr/sap/SAPBusinessOne/WebClient/env.sh

# Verify
sudo grep WEBCLIENT_PORT /usr/sap/SAPBusinessOne/WebClient/env.sh
# Must show: export WEBCLIENT_PORT=8444

# Restart WebClient
sudo systemctl restart webclient
sleep 25

# Verify WebClient on new port
ss -tlnp | grep 8444
# Must show *:8444 listening

# Verify in log
sudo tail -3 /usr/sap/SAPBusinessOne/WebClient/logs/gate-$(date +%Y-%m-%d)-0.log
# Must show: Netty started on port 8444
```

**Rollback:**
```bash
sudo cp /usr/sap/SAPBusinessOne/WebClient/env.sh.bak.20260408 \
  /usr/sap/SAPBusinessOne/WebClient/env.sh
sudo systemctl restart webclient
```

---

## Step 8 — Test nginx (Must Pass Before Touching SLD)

Run these tests from both the Linux server and a browser:

```bash
# From Linux server
curl -sk -o /dev/null -w '%{http_code}\n' https://sysops727.dolcefood.com:8443/sld/sld0100.svc
# Expected: 200

curl -sk -o /dev/null -w '%{http_code}\n' https://sysops727.dolcefood.com:8443/auth
# Expected: 303 (redirect to login — normal)

curl -sk -o /dev/null -w '%{http_code}\n' https://sysops727.dolcefood.com
# Expected: 302 (redirect to login — normal)

curl -sk -o /dev/null -w '%{http_code}\n' https://sysops727.dolcefood.com:8443/ControlCenter/
# Expected: 200
```

**Do not proceed to Step 9 if any test fails.**

---

## Step 9 — Update SLD External Addresses

> **This step modifies SAP B1 configuration. Revertible but impactful.**

Open in browser on Windows machine:
```
https://172.31.91.202:40000/ControlCenter/
```

Navigate to **System Landscape → Security tab** → click **Edit**

In the **Update Address** dialog, there are SEPARATE fields for hostname and port:

| Field | Address box | Port box |
|-------|------------|----------|
| Authentication Server Address | `https://sysops727.dolcefood.com` | `8443` |
| SLD Address | `https://sysops727.dolcefood.com` | `8443` |

> **Important:** Do NOT put the port inside the address box. Use the separate port field.

Click **Update** → SAP shows a caution warning → click **Yes**.

**Expected confirmation message:**
> "The authentication server address was updated successfully. Please restart all component services and log into the SLD control center again."
> "The SLD address was updated successfully."

---

## Step 10 — Update Keycloak Hostname

> **Critical step — this was the issue encountered during this installation.**

After updating the SLD addresses, SAP B1 services now tell components that the auth server is at `sysops727.dolcefood.com:8443`. When WebClient tries to authenticate, it builds a JWT with audience = `https://sysops727.dolcefood.com:8443/auth/...`. But Keycloak still thinks its URL is `172.31.91.202:40020`, so it rejects the JWT with:

```
invalid_client: Token audience doesn't match domain.
Expected: https://172.31.91.202:40020/auth/...
Got: https://sysops727.dolcefood.com:8443/auth/...
```

**Fix:** Update Keycloak's hostname in its config file.

```bash
# Backup first
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf \
  /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf.bak.$(date +%Y%m%d)

# Change hostname from internal IP to external domain
sudo sed -i 's/hostname=172.31.91.202/hostname=sysops727.dolcefood.com/' \
  /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf

# Add hostname-port=8443 (tells Keycloak what port to use in token URLs)
sudo sed -i '/^hostname=sysops727.dolcefood.com/a hostname-port=8443' \
  /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf

# Verify — should show all three lines
sudo grep -E '(hostname|https-port)' /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf
# https-port=40020         ← Keycloak still listens on 40020 (unchanged)
# hostname=sysops727.dolcefood.com  ← external hostname for token URLs
# hostname-port=8443       ← port used in token URLs
# hostname-strict=false    ← still accepts connections from any hostname

# Restart Keycloak only
sudo systemctl restart sapb1servertools-authentication
sleep 25

# Verify Keycloak still on port 40020
ss -tlnp | grep 40020
```

**Why this works:**
- `https-port=40020` — Keycloak still binds and listens on port 40020 internally
- `hostname=sysops727.dolcefood.com` — Keycloak uses this as its issuer URL in tokens
- `hostname-port=8443` — tokens contain port 8443 in URLs (matching nginx's external port)
- `hostname-strict=false` — Keycloak still accepts connections from `172.31.91.202` (for internal services like thick client)

**Rollback:**
```bash
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf.bak.20260408 \
  /usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf
sudo systemctl restart sapb1servertools-authentication
```

---

## Step 11 — Restart All SAP B1 Services

After updating both SLD addresses and Keycloak hostname, restart all services in order:

```bash
sudo systemctl restart sapb1servertools
sleep 30

sudo systemctl restart sapb1servertools-authentication
sleep 25

sudo systemctl restart webclient
sleep 25

sudo systemctl restart sldagent
sleep 5

# Verify all running
sudo systemctl status sapb1servertools sapb1servertools-authentication \
  webclient sldagent b1s50000 --no-pager | grep -E '(●|Active:)'
```

**Expected states:**
- `sapb1servertools` → `active (running)`
- `sapb1servertools-authentication` → `active (exited)` ← normal for one-shot
- `webclient` → `active (exited)` ← normal, Java processes run in background
- `sldagent` → `active (running)`
- `b1s50000` → `active (running)`

**Verify WebClient Java process is actually running:**
```bash
ss -tlnp | grep 8444
# Must show *:8444 — if missing, WebClient failed, check logs:
sudo tail -20 /usr/sap/SAPBusinessOne/WebClient/logs/gate-$(date +%Y-%m-%d)-0.log
```

---

## Step 12 — SLD External Mapping

In Control Center (now accessible via `https://sysops727.dolcefood.com:8443/ControlCenter/`):

Navigate to **System Landscape → External Mapping tab** → click **Register**

| Field | Value |
|-------|-------|
| Component | `Web Client for SAP Business One` |
| Hostname/IP Address | `[172.31.91.202]` (select from dropdown) |
| Service URL | `https://172.31.91.202:443` (auto-populated — keep as-is) |
| External URL | `https://sysops727.dolcefood.com` |

Click **OK**.

> **Why Service URL stays as :443:** nginx now listens on port 443 and proxies to WebClient:8444. So `172.31.91.202:443` effectively reaches WebClient via nginx. This is correct.

After saving, restart WebClient:
```bash
sudo systemctl restart webclient
sleep 25
ss -tlnp | grep 8444  # confirm still running
```

---

## Step 13 — Final Verification

### From the Linux server:
```bash
curl -sk -o /dev/null -w 'SLD:         %{http_code}\n' https://sysops727.dolcefood.com:8443/sld/sld0100.svc
curl -sk -o /dev/null -w 'Auth:        %{http_code}\n' https://sysops727.dolcefood.com:8443/auth
curl -sk -o /dev/null -w 'WebClient:   %{http_code}\n' https://sysops727.dolcefood.com
curl -sk -o /dev/null -w 'CtrlCenter:  %{http_code}\n' https://sysops727.dolcefood.com:8443/ControlCenter/
```

Expected: `200`, `303`, `302`, `200`

### From an external browser (outside VPC):
- `https://sysops727.dolcefood.com` → SAP B1 Web Client login ✅
- `https://sysops727.dolcefood.com:8443/ControlCenter/` → SAP B1 Control Center ✅

### From Windows SAP B1 thick client:
- Click **Web Client** button → browser opens `https://sysops727.dolcefood.com/webx/index.html` → logged in via SSO ✅

---

## nginx Management Commands

```bash
# Start nginx
sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -c conf/nginx.conf

# Stop nginx
sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s stop

# Reload config (no downtime)
sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s reload

# Test config syntax
sudo /usr/local/nginx/sbin/nginx -t -p /usr/local/nginx/ -c conf/nginx.conf

# Check nginx is running
ps aux | grep nginx | grep -v grep

# Check nginx logs
sudo tail -f /usr/local/nginx/logs/error.log
sudo tail -f /usr/local/nginx/logs/access.log
```

> **Note:** nginx does not start automatically on server reboot. See the "Startup on Boot" section below.

---

## Making nginx Start on Boot

nginx needs to start automatically after a server reboot, and it must start AFTER all SAP B1 services are running (otherwise the proxied services aren't ready).

Create a systemd service:

```bash
sudo tee /etc/systemd/system/nginx-sap.service > /dev/null <<'EOF'
[Unit]
Description=nginx reverse proxy for SAP B1 external access
After=sapb1servertools.service webclient.service
Wants=sapb1servertools.service

[Service]
Type=forking
PIDFile=/usr/local/nginx/logs/nginx.pid
ExecStartPre=/usr/local/nginx/sbin/nginx -t -p /usr/local/nginx/ -c conf/nginx.conf
ExecStart=/usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -c conf/nginx.conf
ExecReload=/usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s reload
ExecStop=/usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s stop
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable nginx-sap
```

---

## SSL Certificate Renewal

The Let's Encrypt certificate expires every 90 days. To renew:

1. Add a NEW TXT record in GoDaddy for `_acme-challenge.sysops727` (or update the existing one)
2. Run on the server:
```bash
~/.acme.sh/acme.sh --issue --dns \
  -d sysops727.dolcefood.com \
  --yes-I-know-dns-manual-mode-enough-go-ahead-please
```
3. Get the new TXT value from the output, add it to DNS
4. Wait for propagation, then:
```bash
~/.acme.sh/acme.sh --renew \
  -d sysops727.dolcefood.com \
  --yes-I-know-dns-manual-mode-enough-go-ahead-please
```
5. Copy new cert to nginx:
```bash
sudo cp ~/.acme.sh/sysops727.dolcefood.com_ecc/fullchain.cer /usr/local/nginx/cert/server.cer
sudo cp ~/.acme.sh/sysops727.dolcefood.com_ecc/sysops727.dolcefood.com.key /usr/local/nginx/cert/server.key
sudo /usr/local/nginx/sbin/nginx -p /usr/local/nginx/ -s reload
```

---

## Troubleshooting

### WebClient fails to start after restart (Can't connect to SLD)

**Symptom:** `webclient.service` shows `active (exited)` but port 8444 is not listening. Log shows `Can't connect to SLD`.

**Cause:** Services started before HANA or SLD was ready.

**Fix:**
```bash
sudo systemctl restart webclient
sleep 25
ss -tlnp | grep 8444
```

### Keycloak JWT audience mismatch

**Symptom:** WebClient log shows:
```
invalid_client: Token audience doesn't match domain.
Expected: https://172.31.91.202:40020/auth/...
Got: https://sysops727.dolcefood.com:8443/auth/...
```

**Cause:** Keycloak `hostname` in `sapb1.conf` still set to internal IP after SLD addresses were updated.

**Fix:** See Step 10 — update `hostname` and add `hostname-port` in sapb1.conf.

### nginx port 443 conflict with WebClient

**Symptom:** nginx fails to start, error: `bind() to 0.0.0.0:443 failed (98: Address already in use)`

**Cause:** WebClient gate.jar still running on port 443.

**Fix:** Ensure `WEBCLIENT_PORT=8444` in env.sh and WebClient restarted before starting nginx.

### SLD/Auth unreachable from external browser

**Symptom:** `https://sysops727.dolcefood.com:8443` times out.

**Cause:** AWS Security Group port 8443 not open.

**Fix:** Add inbound rule for TCP port 8443 in AWS Security Group.

### Control Center redirects to internal IP after SLD address update

**Symptom:** After saving new SLD address, browser redirects to `172.31.91.202:40000` instead of `sysops727.dolcefood.com:8443`.

**Cause:** Browser cached old URL.

**Fix:** Clear browser cache or open in incognito, use `https://sysops727.dolcefood.com:8443/ControlCenter/`.

---

## Key File Locations Summary

| File | Purpose |
|------|---------|
| `/usr/local/nginx/conf/nginx.conf` | Main nginx config |
| `/usr/local/nginx/conf/b1c_extAddress.conf` | Upstream and server block definitions |
| `/usr/local/nginx/conf/b1c_proxy_common.conf` | Proxy headers (SAP template) |
| `/usr/local/nginx/conf/b1c_proxy_common_ext.conf` | External address header (SAP template) |
| `/usr/local/nginx/cert/server.cer` | SSL certificate (fullchain) |
| `/usr/local/nginx/cert/server.key` | SSL private key |
| `/usr/local/nginx/html/ControlCenter/` | SLDControlCenter.war extracted |
| `/usr/local/nginx/logs/error.log` | nginx error log |
| `/usr/sap/SAPBusinessOne/WebClient/env.sh` | WebClient environment (port config) |
| `/usr/sap/SAPBusinessOne/WebClient/env.sh.bak.20260408` | Backup of original env.sh |
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf` | Keycloak configuration |
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf.bak.20260408` | Backup of original Keycloak config |
| `~/.acme.sh/sysops727.dolcefood.com_ecc/` | SSL certificate files from acme.sh |

---

## Access URLs (Final)

| What | URL |
|------|-----|
| **SAP B1 Web Client (external)** | `https://sysops727.dolcefood.com` |
| **SAP B1 Control Center (external)** | `https://sysops727.dolcefood.com:8443/ControlCenter/` |
| **Keycloak Admin (external)** | `https://sysops727.dolcefood.com:8443/auth/admin` |
| **SAP B1 Web Client (internal)** | `https://172.31.91.202:443` (via nginx) |
| **SAP B1 Control Center (internal)** | `https://172.31.91.202:40000/ControlCenter/` |
| **Service Layer API** | `https://172.31.91.202:50000/b1s/v1/` (internal only) |

---

## References

- [SAP Blog: Making SAP B1 Web Client accessible externally using nginx](https://community.sap.com/t5/enterprise-resource-planning-blog-posts-by-sap/making-sap-business-one-web-client-accessible-externally-using-nginx-as-a/ba-p/13739843)
- [SAP Help: Configure Nginx Reverse Proxy (HANA)](https://help.sap.com/docs/SAP_BUSINESS_ONE_ADMIN_GUIDE_HANA/1a2fc202f7f64336abf9fbc957d9b9ba/6091ef3)
- nginx template source: `Technical/nginx_conf OP 2602/`
- Linux Server reference: `Technical/LINUX_SERVER_GUIDE.md`
