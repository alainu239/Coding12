# Quick Start - Arista Switch Manager

## 5-Minute Setup Guide

### Step 1: Install Python (if not installed)
- Download from https://www.python.org/downloads/
- Check "Add Python to PATH" during installation
- Verify with: `python --version`

### Step 2: Navigate and Install Dependencies
```bash
cd Coding12
pip install -r requirements.txt
```

This installs: Flask, Netmiko, Paramiko, Pandas

### Step 3: Start the Application
```bash
python app.py
```

You'll see: "Running on http://0.0.0.0:5002"

### Step 4: Open Browser & Connect
- Go to: **http://localhost:5002**
- Enter your Arista switch details:
  - IP Address (e.g., `192.168.1.1`)
  - Username (typically `admin` or `arista`)
  - Password
- Click **"📡 Connect to Switch"**

### Step 5: Explore Features!

Once connected, click the **👁️ View** button to see:
- 🖥️ System Information (model, serial, uptime)
- 🔌 Interface Status & Statistics (RX/TX bytes, errors)
- 🔄 BGP Peers (peer status, AS numbers)
- 🔗 OSPF Neighbors (neighbor states)
- ⚙️ Hardware Health (temp, fans, power supplies)
- 📄 Running Configuration (full config export)
- 📋 System Logs (event monitoring)

### Quick Actions Available:
- **Custom Commands**: Run any CLI command via the Custom Commands panel
- **Export Data**: Download reports as CSV files for analysis
- **Monitor Health**: Real-time interface statistics and error rates

## What You Can Do Now

✅ Monitor multiple Arista switches simultaneously  
✅ Track interface traffic and error statistics in real-time  
✅ View BGP peer status and OSPF neighbor states  
✅ Monitor hardware health (temperature, fans, power)  
✅ Export configurations and reports for documentation  
✅ Run custom CLI commands for troubleshooting  

**Happy networking!** 🚀

For more details, see [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md)
