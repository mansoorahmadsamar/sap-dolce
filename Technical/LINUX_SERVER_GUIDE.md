# Linux Production Server — Complete Technical Guide
**Dolce Food | SAP Business One + HANA**
**Last Updated:** March 10, 2026

---

## 1. What Is This Machine?

This is the **SAP Business One production server** hosted on AWS EC2. It runs two major enterprise systems on a single Linux machine:

1. **SAP HANA 2.0** — The in-memory database engine that stores all company data
2. **SAP Business One Server Tools** — The application layer (Service Layer, Web Client, Keycloak auth, SLD, License Manager, etc.)

Both are installed on the same server. The Windows machine (client) connects to this server for all operations.

---

## 2. Server Identity

| Detail | Value |
|--------|-------|
| **Hostname** | `sapci` |
| **Public IP** | `107.22.245.212` |
| **Private IP** | `172.31.91.202` |
| **AWS Instance ID** | `i-087f10e8d6a8b4a55` |
| **AWS Instance Type** | `r6i.4xlarge` |
| **AWS Region** | `us-east-1` (US East N. Virginia) |
| **Availability Zone** | `us-east-1a` |

---

## 3. Operating System

| Detail | Value |
|--------|-------|
| **OS** | SUSE Linux Enterprise Server (SLES) 15 SP5 |
| **Variant** | SLES for SAP Applications (`sles-sap`) |
| **Kernel** | `5.14.21-150500.55.91-default` |
| **Architecture** | x86_64 |

> **Note:** This is **SUSE Linux Enterprise Server** (commercial, licensed) — NOT openSUSE. SLES for SAP is a certified, paid OS specifically optimized for SAP workloads.

---

## 4. Hardware (AWS r6i.4xlarge)

| Resource | Spec |
|----------|------|
| **CPU** | Intel Xeon Platinum 8375C @ 2.90GHz |
| **vCPUs** | 16 (8 cores × 2 threads, 1 socket) |
| **RAM** | 128 GB (123 GB usable) |
| **Swap** | 2 GB |

---

## 5. Disk Layout & Partitions

The server uses **7 separate NVMe disks** — each dedicated to a specific purpose. This is the SAP-recommended storage layout for HANA.

| Device | Mount Point | Size | Used | Type | Purpose |
|--------|------------|------|------|------|---------|
| `nvme0n1p3` | `/` | 50 GB | 8.7 GB | xfs | OS root filesystem |
| `nvme0n1p2` | `/boot/efi` | 20 MB | 3 MB | vfat | EFI boot partition |
| `nvme1n1` | `/usr/sap` | 50 GB | 43 GB | xfs | SAP B1 application installation |
| `nvme2n1` (LVM) | `/hana/data` | 149 GB | 29 GB | xfs | HANA database data files |
| `nvme5n1` (LVM) | `/hana/log` | 63 GB | 12 GB | xfs | HANA transaction log files |
| `nvme6n1` | `/hana/shared` | 300 GB | 51 GB | xfs | HANA shared (binaries, config, backups) |
| `nvme3n1` | `/backup` | 512 GB | 555 MB | xfs | Backup storage |
| `nvme4n1` | `/media` | 50 GB | 84 MB | xfs | Installation media / software packages |

**HANA data and log use LVM (Logical Volume Manager):**
- `vghanadata` → `lvhanadata` → `/hana/data`
- `vghanalog` → `lvhanalog` → `/hana/log`

---

## 6. SAP HANA Installation

### Version
```
SAP HANA 2.0  —  Version 2.00.059.13 (Revision 59)
```

### Instance
| Detail | Value |
|--------|-------|
| **Instance ID** | `HDB` |
| **Instance Number** | `00` |
| **Tenant DB** | `HDB` |
| **Company Schema** | `DBDOCLE` (Dolce Food company data) |
| **Keycloak Schema** | `B1AS` (authentication data) |
| **SLD Schema** | `SLDDATA` |

### HANA Directory Structure
```
/hana/
├── data/          → HANA data volumes (nvme2n1, LVM, 149 GB)
├── log/           → HANA transaction logs (nvme5n1, LVM, 63 GB)
└── shared/
    ├── HDB/       → HANA installation & binaries
    │   ├── HDB00/ → Instance HDB00 files & config
    │   ├── exe/   → HANA executables
    │   ├── global/→ Global config
    │   ├── hdbclient/ → HANA client tools (hdbsql etc.)
    │   └── hdbstudio/ → HANA Studio
    └── backup_service/ → SAP B1 backup service files
```

### Key HANA Commands
```bash
# Switch to HANA admin user
su - hdbadm

# Start HANA
/usr/sap/HDB/HDB00/HDB start

# Stop HANA
/usr/sap/HDB/HDB00/HDB stop

# Check HANA processes
/usr/sap/HDB/HDB00/HDB info

# Connect via hdbsql (as hdbadm)
sudo -u hdbadm /usr/sap/HDB/HDB00/exe/hdbsql -i 00 -u SYSTEM -p '@dminDB25' -d HDB
```

### HANA OS Tuning (saptune)
The server uses `saptune` to apply SAP-recommended OS kernel parameters for HANA:
- **Applied solution:** `HANA`
- **SAP Notes applied:** 941735, 1771258, 1868829, 1980196, 2578899, 2684254, 2382421, 2534844, 2993054, 1656250

---

## 7. SAP Business One Installation

### Versions
| Component | Version |
|-----------|---------|
| **SAP B1** | 10.0 (Build B1H1000SP_2411-70004122) |
| **Keycloak** | 24.0.4 |
| **Java** | SAP Machine JDK 17 |

### Installation Directory
```
/usr/sap/SAPBusinessOne/
├── AnalyticsPlatform/     → SAP Analytics (OLAP, dashboards, predictive)
├── AuthenticationService/ → Keycloak SSO service files
├── B1_LOG/                → B1 technical user log
├── B1_SHF/                → B1 Shared Folder (repository, working share)
├── Common/                → Shared components
│   ├── keycloak/          → Keycloak installation & config
│   ├── sapmachine_17/     → Java runtime (SAP Machine JDK 17)
│   ├── tomcat/            → Apache Tomcat (main portal server)
│   └── support/           → SAP support tools (SLDInstallerTool etc.)
├── EDS/                   → Electronic Document Service
├── GatewayService/        → API Gateway Service
├── SCSWWorkingShare/      → Central working share
├── SLDAgent/              → SLD Agent
├── Server/                → Core server files
├── ServerTools/           → License Manager, SLD, Mailer, etc.
├── ServiceLayer/          → REST API Service Layer
├── WebClient/             → SAP B1 Web Client (browser UI)
├── home/                  → Service user home directories
└── logs/                  → Installation & runtime logs
```

### Installed Features
```
B1ServerToolsSLD          - System Landscape Directory
B1ServerToolsLicense      - License Manager
B1ServerToolsJobService   - Job Service
B1ServerToolsMobileService- Mobile Service
B1SLDAgent                - SLD Agent
B1WebClient               - Web Client (browser)
B1BackupService           - Backup Service
B1ServiceLayerComponent   - Service Layer (REST API)
B1ElectronicDocumentService - EDS
B1APIGatewayService       - API Gateway
B1AnalyticsOlap           - Analytics OLAP
B1AnalyticsTomcat*        - Analytics dashboards
```

---

## 8. Running Services

| Service | Status | Purpose |
|---------|--------|---------|
| `sapb1servertools` | active (running) | License Manager + SLD + Core Server Tools |
| `sapb1servertools-authentication` | active (exited✓) | Keycloak SSO authentication |
| `b1s50000` | active (running) | Service Layer — Load Balancer (port 50000) |
| `b1s50001` | active (running) | Service Layer — Node 1 (port 50001) |
| `b1s50002` | active (running) | Service Layer — Node 2 (port 50002) |
| `b1s50003` | active (running) | Service Layer — Node 3 (port 50003) |
| `b1s50004` | active (running) | Service Layer — Node 4 (port 50004) |
| `sapb1edfbackend` | active (running) | Electronic Document Framework backend |
| `sldagent` | active (running) | SLD Agent (system registration) |
| `saphostagent` | active (running) | SAP Host Agent |
| `saptune` | active (exited✓) | OS kernel tuning for SAP/HANA |
| `sapinit` | active (exited✓) | SAP startup init |

> `active (exited)` is **normal** — means one-shot service completed successfully.

### Service Start/Stop Commands
```bash
# Start all (use start_script.sh)
sudo bash /path/to/start_script.sh

# Individual service control
sudo systemctl start|stop|restart|status <service-name>

# Check all SAP services at once
sudo systemctl status sapb1servertools sapb1servertools-authentication b1s50000 sldagent --no-pager
```

---

## 9. Network & Ports

### Network Interfaces
| Interface | IP | Purpose |
|-----------|-----|---------|
| `eth0` | `172.31.91.202` | Primary — AWS VPC private IP |
| Public | `107.22.245.212` | AWS Elastic IP (external access) |
| `docker0` | `172.17.0.1` | Docker bridge (unused) |

### Open Ports
| Port | Process | Purpose |
|------|---------|---------|
| `22` | `sshd` | SSH access |
| `40000` | `java` (Tomcat) | SAP B1 main portal — **primary access port** |
| `40020` | `java` (Keycloak) | Keycloak authentication / admin console |
| `40021` | — | Keycloak management HTTP port |
| `50000` | `httpd` | Service Layer — Load Balancer |
| `50001–50004` | `httpd` | Service Layer — Individual nodes |
| `443` | `java` (WebClient) | SAP B1 Web Client HTTPS |
| `30013` | `hdbnameserver` | HANA DB — System DB connection port |
| `30003` | `hdbindexserver` | HANA DB — Tenant DB index server (internal) |
| `8000` | `hdbwebdispatcher` | HANA Web Dispatcher (internal) |

---

## 10. Access URLs

| What | URL |
|------|-----|
| **SAP B1 Web Client** | `https://107.22.245.212:40000` |
| **SAP B1 Control Center** | `https://107.22.245.212:40000/ControlCenter/` |
| **Keycloak Admin Console** | `https://107.22.245.212:40020/auth/admin` |
| **Service Layer API** | `https://107.22.245.212:50000/b1s/v1/` |

> **Domain `sap.dolcefood.com` is NOT active.** An Nginx reverse proxy was set up to route the domain to the server but was never completed successfully. The system is accessed via direct IP only.

---

## 11. System Users

| User | UID | Purpose |
|------|-----|---------|
| `ec2-user` | — | AWS default admin user — SSH access via PEM key |
| `hdbadm` | 1002 | HANA DB administrator — manages HANA processes |
| `sapadm` | 172 | SAP local administrator (like SA user, DB auth) |
| `b1service0` | 1004 | SAP B1 service user — runs all B1 processes |
| `b1techuser` | 158 | SAP B1 technical user |

### SSH Access
```bash
ssh -i "Technical/sap-dev.pem" ec2-user@107.22.245.212
```

---

## 12. Key Configuration Files

| File | Purpose |
|------|---------|
| `/usr/sap/SAPBusinessOne/.installer.properties` | B1 installation config — all component settings |
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf` | Keycloak main config |
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf` | Keycloak environment variables |
| `/usr/sap/SAPBusinessOne/Common/keycloak/bin/startup.sh` | Keycloak startup script |
| `/usr/sap/SAPBusinessOne/Common/tomcat/conf/server.xml` | Tomcat server config (port 40000, SSL) |
| `/usr/sap/HDB/SYS/profile/HDB_HDB00_sapci` | HANA instance profile |
| `/etc/systemd/system/sapb1servertools.service` | Systemd service definition |
| `/etc/systemd/system/sapb1servertools-authentication.service` | Auth service definition |

---

## 13. Log Locations

| Log | Path | How to View |
|-----|------|-------------|
| **Tomcat (main portal)** | `/usr/sap/SAPBusinessOne/Common/tomcat/logs/catalina.out` | `tail -f ...` |
| **Keycloak (auth)** | `/usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log` | `tail -n 100 ...` |
| **ServerTools SLD** | `/var/log/SAPBusinessOne/ServerTools/SLD/` | `ls -la` then read |
| **License Manager** | `/var/log/SAPBusinessOne/ServerTools/License/` | |
| **Service Layer** | `/var/log/SAPBusinessOne/ServerTools/ServiceLayerController/` | |
| **Backup Service** | `/var/log/SAPBusinessOne/BackupService/logs/` | |
| **SLD Agent** | `/var/log/SAPBusinessOne/SLDAgent/` | |
| **B1 Installation logs** | `/usr/sap/SAPBusinessOne/logs/` | |
| **Security logs** | `/var/log/SAPBusinessOne/Security/` | |

```bash
# Live Tomcat log
tail -f /usr/sap/SAPBusinessOne/Common/tomcat/logs/catalina.out

# Last 100 lines Keycloak
sudo tail -100 /usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log

# Check DI server service
sudo systemctl status b1-diserverservice
```

---

## 14. HANA Backup Configuration

Backups are configured via SAP B1 Backup Service:
- **Backup target:** `/hana/shared/backup_service/backups`
- **Backup logs:** `/var/log/SAPBusinessOne/BackupService/logs/`
- **Backup working dir:** `/tmp/backup_service`
- **Dedicated backup disk:** `/backup` (512 GB, nvme3n1)

---

## 15. What is NOT Working

| Feature | Status | Notes |
|---------|--------|-------|
| **Domain `sap.dolcefood.com`** | ❌ Not working | Nginx was installed and configured but the setup was incomplete. DNS record exists (AWS), SSL cert was from Let's Encrypt but Nginx is not installed on the server currently (`nginx not found`). Access via direct IP only. |
| **Port 80/443 via domain** | ❌ Not working | Related to above |

---

## 16. Healthy System Checklist

Run this after every reboot to confirm everything is up:

```bash
# 1. Check HANA is running
sudo -u hdbadm /usr/sap/HDB/HDB00/HDB info | grep hdbindexserver

# 2. Check all SAP B1 services
sudo systemctl status sapb1servertools sapb1servertools-authentication \
  b1s50000 b1s50001 b1s50002 sldagent --no-pager | grep -E '(●|Active:)'

# 3. Check memory (should be ~27 GB used after full startup)
free -h

# 4. Check disk space (watch /usr/sap — currently 86% used)
df -h /usr/sap /hana/data /hana/log /hana/shared /backup

# 5. Test Service Layer login
curl -sk -X POST 'https://127.0.0.1:50000/b1s/v1/Login' \
  -H 'Content-Type: application/json' \
  -d '{"UserName":"manager","Password":"<pwd>","CompanyDB":"DBDOCLE"}'
```

> **Warning:** `/usr/sap` is at **86% usage** (43 GB of 50 GB). Monitor this closely — if it fills up, SAP B1 services will crash.
