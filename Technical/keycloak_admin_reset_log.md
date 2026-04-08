# Keycloak Admin Bootstrap — Recovery Log
**Date:** March 10, 2026
**Purpose:** Reset SAP B1 manager password via Keycloak admin console

---

## Root Cause Analysis

- Keycloak admin user was **never created** during initial setup
- `ADMIN_PASSWD_PROTECTED` is missing from `env.conf` → bootstrap block in `startup.sh` was never executed
- Master realm has **0 users** in HANA `B1AS.USER_ENTITY`
- SAP B1 uses HANA federation for user auth (not standard Keycloak local users)
- OUSR `PASSWORD` field alone is not what Keycloak validates against (direct DB hash changes failed)

---

## Original Files (Before Any Changes)

### /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf (ORIGINAL)
```
JAVA_HOME='/usr/sap/SAPBusinessOne/Common/sapmachine_17'
SLD_INSTALLER_TOOL_PATH='/usr/sap/SAPBusinessOne/Common/support/bin/SLDInstallerTool.jar'
HDBSQL='/hana/shared/HDB/hdbclient/hdbsql'
HANA_HOST=172.31.91.202
HANA_INSTANCE=00
HANA_TENANT_DB=HDB
HANA_USER_PROTECTED='MEoyZWtWbWZUVzNan8h6VbyaZ01sY0R2GQ0p9rpMtwZYFQ=='
HANA_PASSWORD_PROTECTED='R0tXS2ZKMmw1ek5FaQ7eLfk9toVp8nHFNER4vrtumZZXjAJ16Q=='
HTTPS_KEYSTORE_PASSWORD_PROTECTED='ZGxzYWN3Q1c2ZFp3XWBXiuDwOJwsUYc+mDhniWR0i/vWCQZfij0='
JAVA_OPTS_APPEND='-Djavax.net.ssl.trustStore=/var/lib/ca-certificates/java-cacerts'
```

### OUSR manager record (ORIGINAL — do NOT lose this)
```
USER_CODE : manager
PASSWORD  : 44FB2F388E5E0D93C7FB9BF90EC113E2DCC171AA73B4A4DB07EA81B6297361D2
Locked    : N
FailedLog : 0
LastPwdSet: 2025-08-26
```

### Keycloak Admin Username (from startup.sh)
```
KEYCLOAK_ADMIN = b1admin   (hardcoded in startup.sh)
```

---

## Steps Executed

### Step 1 — Backup env.conf on server
```bash
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf \
        /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf.bak
```

### Step 2 — Add bootstrap admin credentials to env.conf
Appended to end of env.conf:
```
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=Admin@1234
```
> Note: `b1admin` is the hardcoded username in startup.sh, but `KEYCLOAK_ADMIN` overrides it.
> Temporary password used: `Admin@1234`

### Step 3 — Restart auth service
```bash
sudo systemctl restart sapb1servertools-authentication.service
```
Keycloak will bootstrap the admin user in B1AS schema on first start.

### Step 4 — Login to Keycloak admin console
URL: `https://172.31.91.202:40020/auth/admin`
- Username: `admin`
- Password: `Admin@1234`

### Step 5 — Reset manager password in Keycloak
1. Go to realm: `sapb1`
2. Users → find `hdb@172.31.91.202:30013##dbdocle##manager`
3. Credentials tab → Set Password → new password
4. Uncheck "Temporary"

### Step 6 — CLEANUP (CRITICAL — must do after login works)
Remove the temp lines from env.conf and restore:
```bash
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf.bak \
        /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf
sudo systemctl restart sapb1servertools-authentication.service
```

---

## Rollback

If anything goes wrong:
```bash
# Restore env.conf
sudo cp /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf.bak \
        /usr/sap/SAPBusinessOne/Common/keycloak/conf/env.conf

# Restore OUSR original hash
hdbsql: UPDATE "DBDOCLE"."OUSR"
        SET "PASSWORD" = '44FB2F388E5E0D93C7FB9BF90EC113E2DCC171AA73B4A4DB07EA81B6297361D2',
            "Locked" = 'N', "FailedLog" = 0
        WHERE "USER_CODE" = 'manager';

# Restart auth service
sudo systemctl restart sapb1servertools-authentication.service
```
