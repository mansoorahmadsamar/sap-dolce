#!/bin/bash

echo "==========================================="
echo "🚀 SAP Business One Service Restart Script"
echo "==========================================="

# Switch to HANA DB admin and start DB
echo "🔁 Starting HANA Database..."
su - hdbadm -c "/usr/sap/HDB/HDB00/HDB start"

# Wait a few seconds for HANA to stabilize
sleep 10

# Restart Server Tools (License Manager, SLD, etc.)
echo "🔁 Restarting SAP B1 Server Tools..."
sudo systemctl restart sapb1servertools.service

# Restart Authentication Service (optional, if used)
echo "🔁 Restarting Authentication Service..."
sudo systemctl restart sapb1servertools-authentication.service

# Restart Service Layer (all linked ports)
echo "🔁 Restarting B1 Service Layer..."
sudo systemctl restart b1s.service

# Optional: Restart individual service ports (if needed)
# sudo systemctl restart b1s50000.service b1s50001.service b1s50002.service

# Restart Web Client (optional)
echo "🔁 Restarting Web Client..."
sudo systemctl restart webclient.service

# Restart SLD Agent (optional)
echo "🔁 Restarting SLD Agent..."
sudo systemctl restart sldagent.service

echo "✅ All SAP Business One services restarted successfully."
