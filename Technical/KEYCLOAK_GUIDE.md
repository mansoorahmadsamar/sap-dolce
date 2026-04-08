# Keycloak — SAP Business One | Complete Guide
**Last Updated:** March 10, 2026

---

## 1. What is Keycloak in SAP B1?

Keycloak is the **authentication and identity management service** embedded in SAP Business One. It handles all logins for:
- SAP B1 Web Client
- SAP B1 Desktop Client
- SAP B1 Service Layer API
- SAP Control Center

When a user logs into SAP B1 with username/password, the request goes to Keycloak first. Keycloak validates the credentials and issues a token. SAP B1 trusts that token and allows access.

**Key point:** Passwords are NOT stored in Keycloak directly for B1 users. Keycloak uses **HANA User Federation** — it delegates password validation to the SAP B1 company database (OUSR table via a custom SPI provider).

---

## 2. Access URLs

| URL | Purpose |
|-----|---------|
| `https://172.31.91.202:40020/auth/admin` | Keycloak Admin Console (direct IP) |
| `https://sap.dolcefood.com/auth/admin` | Keycloak Admin Console (domain) |
| `https://172.31.91.202:40020/auth/realms/sapb1` | SAP B1 realm info |
| `https://172.31.91.202:40020/auth/realms/master` | Master realm info |

---

## 3. Admin Credentials

| Field | Value |
|-------|-------|
| **Username** | `admin` |
| **Password** | `Admin@1234` |
| **Realm** | `master` (for admin login) |

> **Important:** These credentials were bootstrapped on March 10, 2026 by adding `KEYCLOAK_ADMIN` and `KEYCLOAK_ADMIN_PASSWORD` to `env.conf`. The admin user is now stored permanently in HANA `B1AS` schema.

---

## 4. Realms

Keycloak uses **realms** to separate authentication contexts.

| Realm | Purpose |
|-------|---------|
| `master` | Keycloak admin realm — only for managing Keycloak itself |
| `sapb1` | SAP Business One realm — all B1 users live here |

> Always switch to **SAP Business One** realm when managing B1 users.

---

## 5. SAP B1 Users in Keycloak

B1 users are stored in the `sapb1` realm with a special username format:

```
hdb@<hana_host>:<hana_port>##<company_db>##<user_code>
```

**Example for manager:**
```
hdb@172.31.91.202:30013##dbdocle##manager
```

This means:
- `hdb@` = HANA DB federation
- `172.31.91.202:30013` = HANA server host:port
- `dbdocle` = Company database name (lowercase)
- `manager` = SAP B1 user code

---

## 6. How to Login to Keycloak Admin Console

1. Open browser and go to:
   ```
   https://172.31.91.202:40020/auth/admin
   ```
   *(Accept SSL warning — self-signed cert)*

2. Login with:
   - Username: `admin`
   - Password: `Admin@1234`

3. You will land on the **master** realm — switch to **SAP Business One** realm using the dropdown (top left)

---

## 7. How to Reset a SAP B1 User Password

1. Login to Keycloak admin (see Section 6)
2. Switch realm to **SAP Business One**
3. Click **Users** in the left menu
4. Search for the user (e.g. `manager`)
5. Click on the user → go to **Credentials** tab
6. Click **Reset password**
7. Enter new password
8. **Uncheck "Temporary"** (otherwise user will be forced to change on next login)
9. Click **Save**

---

## 8. Server Configuration

### Service
```
systemctl status sapb1servertools-authentication.service
systemctl restart sapb1servertools-authentication.service
```

### Config Files
| File | Purpose |
|------|---------|
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/sapb1.conf` | Main Keycloak config (HTTPS port, HANA DB connection) |
| `/usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf` | Environment variables (DB credentials, admin bootstrap) |
| `/usr/sap/SAPBusinessOne/Common/keycloak/bin/startup.sh` | Service startup script |

### Key Config Values (sapb1.conf)
```
https-port=40020
hostname=172.31.91.202
db=hana
db-url=jdbc:sap://172.31.91.202:30013?currentSchema=B1AS&databaseName=HDB
db-username=SYSTEM
db-password=@dminDB25
```

### Logs
```bash
sudo cat /usr/sap/SAPBusinessOne/Common/keycloak/data/log/keycloak.log | tail -n 100
```

---

## 9. HANA Database (Keycloak Backend)

Keycloak stores all its data in HANA under schema **`B1AS`**.

| Table | Contents |
|-------|---------|
| `B1AS.USER_ENTITY` | All Keycloak users (master + sapb1 realm) |
| `B1AS.CREDENTIAL` | Password credentials (for non-federated users) |
| `B1AS.REALM` | Realm configurations |

**Connect to check:**
```bash
sudo -u hdbadm /usr/sap/HDB/HDB00/exe/hdbsql -i 00 -u SYSTEM -p '@dminDB25' -d HDB \
  "SELECT \"USERNAME\", \"REALM_ID\" FROM \"B1AS\".\"USER_ENTITY\""
```

---

## 10. How Admin Bootstrap Works (Technical)

The startup script `/usr/sap/SAPBusinessOne/Common/keycloak/bin/startup.sh` has this logic:

```bash
if [[ -n "${ADMIN_PASSWD_PROTECTED:-}" ]]; then
    KEYCLOAK_ADMIN=b1admin
    KEYCLOAK_ADMIN_PASSWORD=$(__decryption "${ADMIN_PASSWD_PROTECTED}")
fi
```

This means:
- If `ADMIN_PASSWD_PROTECTED` is set in `env.conf`, it decrypts it and bootstraps admin as `b1admin`
- If not set (as was our case), no admin is created
- We fixed this by adding `KEYCLOAK_ADMIN=admin` and `KEYCLOAK_ADMIN_PASSWORD=Admin@1234` directly to `env.conf`

---

## 11. Recovery — What We Did on March 10, 2026

**Problem:** SAP B1 manager user could not login. Keycloak admin console had no admin account.

**Steps taken:**
1. Identified Keycloak admin username is `b1admin` (from startup.sh)
2. Found `ADMIN_PASSWD_PROTECTED` was missing from `env.conf`
3. Backed up `env.conf` → `env.conf.bak`
4. Added bootstrap credentials to `env.conf`:
   ```
   KEYCLOAK_ADMIN=admin
   KEYCLOAK_ADMIN_PASSWORD=Admin@1234
   ```
5. Restarted `sapb1servertools-authentication.service`
6. Successfully logged into Keycloak admin at `https://172.31.91.202:40020/auth/admin`
7. Navigated to SAP Business One realm → Users → `hdb@172.31.91.202:30013##dbdocle##manager`
8. Reset manager password via **Credentials → Reset password**

**Backup file location:** `/usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf.bak`

---

## 12. Cleanup After Password Reset (OPTIONAL)

The `KEYCLOAK_ADMIN` and `KEYCLOAK_ADMIN_PASSWORD` lines in `env.conf` were used to bootstrap the admin user on first start. The `admin` user is now **permanently stored in HANA `B1AS` schema** — removing these lines will NOT affect your ability to login to Keycloak admin console.

If you want to clean up (recommended for security — removes plaintext password from file):

```bash
# Restore clean env.conf
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf.bak \
        /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf

# Restart auth service
sudo systemctl restart sapb1servertools-authentication.service
```

> **Safe to skip for now.** Keeping the lines in env.conf is not harmful — it just means the credentials are visible in plain text on the server.

---

## 13. Resolution Summary — March 10, 2026

**Problem:** manager user could not login to SAP B1 (desktop + web client).

**Root cause:** Password was changed on Aug 26, 2025 to an unknown value. Keycloak admin account was never bootstrapped so there was no way to reset it through normal means.

**Solution:**
1. Bootstrapped Keycloak admin by adding `KEYCLOAK_ADMIN=admin` / `KEYCLOAK_ADMIN_PASSWORD=Admin@1234` to `env.conf`
2. Restarted auth service — admin user created permanently in HANA B1AS schema
3. Logged into Keycloak admin console at `https://172.31.91.202:40020/auth/admin`
4. Reset manager password in `sapb1` realm → Credentials → Reset password (with Temporary = ON)
5. Desktop client prompted for password change on next login — user set new password
6. Login working on both desktop client and Service Layer API

**Current manager password:** Set by user on March 10, 2026 (after forced reset prompt)
