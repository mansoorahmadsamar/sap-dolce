# SAP Business One - Dolce Food | System Guide

**Last Updated:** March 10, 2026
**Prepared by:** Keyob / Red Flag Consulting
**Client:** Dolce Food

---

## 1. System Overview

This is a **SAP Business One (B1) ERP** deployment for Dolce Food, hosted on AWS cloud infrastructure.

- **ERP System:** SAP Business One v10.0+
- **Database:** SAP HANA (HDB)
- **Authentication:** Keycloak SSO (integrated with SAP B1 Server Tools)
- **Cloud:** AWS (EC2)
- **OS (Server):** SUSE Linux 15
- **Domain:** `sap.dolcefood.com`
- **Company Database:** `DBDOCLE`

---

## 2. Infrastructure — Two Machines

### Machine 1: Linux Production Server (AWS EC2)
> Hosts HANA Database + SAP B1 Server + all services

| Detail        | Value                  |
|---------------|------------------------|
| Public IP     | `107.22.245.212`       |
| Private IP    | `172.31.91.202`        |
| OS            | SUSE Linux 15          |
| Hostname      | `sapci`                |
| SSH User      | `ec2-user`             |
| SSH Port      | `22`                   |
| SSH Key       | `Technical/sap-dev.pem`|

**SSH Access:**
```bash
ssh -i "Technical/sap-dev.pem" ec2-user@107.22.245.212
```

### Machine 2: Windows Client Machine
> Hosts HANA Studio + SAP B1 Client (desktop)

- Used for administration, HANA Studio access, and B1 client login
- Windows 11 Pro
- B1 client configured to connect to `107.22.245.212:40000`

**Windows Registry settings required on client machines:**
```
Key: ValidateSSLCertificate  → DWORD 32-bit → value: 0
Key: LicenseServer           → String       → value: 107.22.245.212:40000
Key: SLDAddress              → String       → value: https://107.22.245.212:40000
```

Files to update (change `localhost` to public IP):
```
C:\Program Files\sap\SAP Business One DI API\Conf\b1-local-machine.xml
C:\Program Files\sap\SAP Business One\Conf\b1-local-machine.xml
```

---

## 3. Access URLs

| Portal                   | URL                                                        |
|--------------------------|------------------------------------------------------------|
| SAP B1 Web Client        | https://sap.dolcefood.com                                  |
| Control Center           | https://sap.dolcefood.com/ControlCenter/                   |
| Control Center (direct)  | https://107.22.245.212:40000/ControlCenter/                |
| Control Center (Fiori)   | https://107.22.245.212:40000/ControlCenter/login-fiori.html|
| Auth / Keycloak          | https://sap.dolcefood.com/auth/                            |
| Service Layer API        | https://107.22.245.212:50000/b1s/v1/                       |

---

## 4. Credentials

> **Keep this file secure. Do not share publicly.**

### Linux Server (SSH)
| User      | Password / Key              | Purpose                        |
|-----------|-----------------------------|--------------------------------|
| `ec2-user`| `Technical/sap-dev.pem`     | SSH access to production server|
| `sapadm`  | `Dolce@2025`                | SAP admin (like SA user, DB auth)|
| `hdbadm`  | `Ultimate@dmin25`           | HANA DB admin user             |

### HANA Database
| User      | Password     | Scope                          |
|-----------|--------------|--------------------------------|
| `SYSTEM`  | `@dminDB25`  | HANA System DB root (HDB)      |

### SAP B1 Application
| User      | Password       | Purpose                        |
|-----------|----------------|--------------------------------|
| `manager` | `Dolce@sap2025`| SAP B1 main admin user (SSO)   |
| B1 SiteUser | `Dolce@sap2025` | Service site user             |

> **Note:** Old manager password was `Sap@dolce2025` — no longer valid.

### SAP Universal ID (Learning Hub / Support Portal)
| Field     | Value                          |
|-----------|--------------------------------|
| Name      | Naveed Arshad                  |
| Email     | technology@dolcefood.com       |
| SAP S-ID  | S0027167195                    |

---

## 5. Services (Linux Server)

All services must be running for the system to work. Check/restart order matters.

### Service Start Order
```bash
# 1. Start HANA Database first
su - hdbadm -c "/usr/sap/HDB/HDB00/HDB start"

# 2. Wait 10 seconds
sleep 10

# 3. Start remaining services
sudo systemctl restart sapb1servertools.service
sudo systemctl restart sapb1servertools-authentication.service
sudo systemctl restart b1s.service
sudo systemctl restart webclient.service
sudo systemctl restart sldagent.service
sudo systemctl restart nginx
```

> Full restart script available at: `Technical/start_script.sh`

### Service Reference Table

| Service                              | Purpose                                      | Expected Status      |
|--------------------------------------|----------------------------------------------|----------------------|
| **HANA DB** (`HDB00`)               | Core database — everything depends on this   | Running (processes)  |
| `sapb1servertools`                   | License Manager + SLD                        | active (running)     |
| `sapb1servertools-authentication`    | Keycloak SSO / Auth service                  | active (exited) ✓    |
| `b1s` / `b1s50000`                  | Service Layer REST API (port 50000)          | active (running)     |
| `webclient`                          | SAP B1 Web UI                                | active (exited) ✓    |
| `sldagent`                           | SLD Agent (system registration)              | active (running)     |
| `nginx`                              | Reverse proxy — HTTPS on sap.dolcefood.com   | active (running)     |

> `active (exited)` is **normal** for `authentication` and `webclient` — they are one-shot services that hand off and exit cleanly with status `0/SUCCESS`.

### Check All Services Status
```bash
sudo systemctl status sapb1servertools.service sapb1servertools-authentication.service b1s.service webclient.service sldagent.service nginx --no-pager
```

### Check HANA Status
```bash
sudo -u hdbadm /usr/sap/HDB/HDB00/HDB info
```

---

## 6. Ports Reference

| Port    | Service                          |
|---------|----------------------------------|
| `22`    | SSH                              |
| `80`    | HTTP → redirects to HTTPS        |
| `443`   | HTTPS (Nginx)                    |
| `40000` | SAP B1 main portal (Tomcat)      |
| `40020` | Auth / Keycloak admin console    |
| `50000` | Service Layer (load balancer)    |
| `30003` | HANA Index Server                |
| `30007` | HANA XS Engine                   |
| `9034`  | Tomcat internal shutdown port    |

---

## 7. HANA Database

| Detail           | Value          |
|------------------|----------------|
| Instance         | `HDB00`        |
| System DB        | `HDB`          |
| Company Schema   | `DBDOCLE`      |
| Admin User       | `SYSTEM`       |
| HANA Admin OS    | `hdbadm`       |

**Connect via hdbsql:**
```bash
sudo -u hdbadm /usr/sap/HDB/HDB00/exe/hdbsql -i 00 -u SYSTEM -p '@dminDB25' -d HDB
```

**Query company users:**
```sql
SELECT "USER_CODE", "U_NAME", "Locked" FROM "DBDOCLE"."OUSR";
```

---

## 8. Authentication — Keycloak SSO

SAP B1 is configured for **SSO-only login** via Keycloak. This means:

- User passwords are managed in **Keycloak**, not directly in HANA `OUSR` table
- Direct username/password login to Service Layer is disabled (`NONE-SSO login` is blocked)
- All logins go through Keycloak at `/auth/` endpoint

**Keycloak realm:** `sapb1`
**Client:** `b1-client-0000-main-sbo`

**Keycloak logs:**
```bash
sudo cat /usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log | tail -n 50
```

**To reset a user password:** Use Keycloak admin CLI (`kcadm.sh`) — do NOT update OUSR table directly.

---

## 9. Nginx (Reverse Proxy)

Nginx sits in front and routes `sap.dolcefood.com` traffic to the internal server.

| Route              | Proxied To                              |
|--------------------|-----------------------------------------|
| `/ControlCenter/`  | `https://172.31.91.202:40000/ControlCenter/` |
| `/auth/`           | `https://172.31.91.202:40020/auth/`     |
| `/` (everything)   | `https://172.31.91.202:40000`           |

- SSL cert: Let's Encrypt (`/etc/letsencrypt/live/sap.dolcefood.com/`)
- HTTP → HTTPS redirect enforced
- Config reference: `nginx_config.md`

```bash
# Test config
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx
```

---

## 10. Key Log Locations

| Log                     | Path                                                                 |
|-------------------------|----------------------------------------------------------------------|
| Tomcat (main server)    | `/usr/sap/SAPBusinessOne/Common/tomcat/logs/catalina.out`           |
| Keycloak (auth)         | `/usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log`     |
| DI Server               | `sudo systemctl status b1-diserverservice`                          |

```bash
# Live tail Tomcat log
tail -f /usr/sap/SAPBusinessOne/Common/tomcat/logs/catalina.out

# Last 100 lines of Keycloak log
cat /usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log | tail -n 100
```

---

## 11. Licenses

| License Type | Users | Period                        | File                                  |
|--------------|-------|-------------------------------|---------------------------------------|
| B01 Dev      | 53    | Jan 29 – Jun 30, 2025         | `Licenses/B01-53.txt`                 |
| B01 Prod     | 104   | Jun 30 – Dec 31, 2025         | `Licenses/Production/B01-104.txt`     |
| B01 Prod     | 177   | Mar 8 – Mar 13, 2026          | `Licenses/Production/Mar 26/B01-177.txt` |
| HDB (HANA)   | —     | Mar 8 – Mar 13, 2026          | `Licenses/Production/Mar 26/HDB-*.txt`|

> **License renewal is critical** — system will stop working if license expires. Current license expires **March 13, 2026**.

---

## 12. Memory Baseline (Fresh Reboot — Healthy System)

> Captured on March 10, 2026 — ~12 minutes after full server reboot.
> If memory usage is significantly higher or a process is missing, something may not have started correctly.

| Metric | Value |
|--------|-------|
| **Total RAM** | 123 GB |
| **Used (healthy)** | ~27 GB (22%) |
| **Free** | ~93 GB |
| **Swap** | 0 B (should always be 0) |

### Per-Process Baseline
| Process | Expected RAM | Purpose |
|---------|-------------|---------|
| `sapb1servertools` (java/Tomcat) | ~8.7 GB | B1 Server Tools |
| `hdbindexserver` | ~5.6 GB | HANA main DB engine |
| `hdbnameserver` | ~3.2 GB | HANA name server |
| `webclient` (tcli + noti + others) | ~3.4 GB | Web client processes |
| `hdbxsengine` | ~1.4 GB | HANA XS engine |
| `sldagent` | ~0.8 GB | SLD Agent |
| Keycloak + gateway services | ~2.5 GB | Auth + API gateway |
| **Total** | **~27 GB** | |

> **Warning signs:** If used memory exceeds 60 GB, or swap is in use, investigate immediately.
> Check with: `free -h` and `ps -eo pid,user,%mem,rss,comm --sort=-rss | head -15`

---

## 13. Implementation Timeline (Reference)

| Date             | Milestone                                      |
|------------------|------------------------------------------------|
| Dec 2024         | Purchase Orders raised                         |
| Jan 29, 2025     | Dev license activated (53 users)               |
| Feb 11, 2025     | HANA commands and setup notes created          |
| Jun 14, 2025     | General SAP B1 setup recorded                  |
| Jun 18, 2025     | GL Accounts configured                         |
| Jun 30, 2025     | Production license activated, production setup |
| Jul 10, 2025     | SAP Universal ID created (Naveed Arshad)       |
| Jul 18–28, 2025  | Implementation presentations prepared          |
| Dec 22–23, 2025  | Go-live readiness checklists finalized (v5)    |
| Mar 8, 2026      | License renewed (177 users)                    |
