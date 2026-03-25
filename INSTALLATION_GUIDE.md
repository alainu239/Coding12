# Arista Switch Manager - Installation Guide

## Prerequisites

### 1. Install Python (Required)

**For Windows:**
1. Download from https://www.python.org/downloads/windows/
2. Run installer and **check "Add Python to PATH"**
3. Verify: `python --version`

**For macOS:**
```bash
# Using Homebrew (recommended)
brew install python@3.12
```

**For Linux:**
```bash
sudo apt update && sudo apt install python3-pip
```

### 2. Install Project Dependencies

```bash
cd Coding12
pip install -r requirements.txt
```

This installs: Flask, Netmiko, Paramiko, Pandas

## Quick Start

1. **Start the application:**
   ```bash
   python app.py
   ```

2. **Open your browser:** http://localhost:5002

3. **Add your first Arista switch** using the web interface

## Configuring Your Arista Switch for SSH Access

### Initial Setup (if not already configured)

On your Arista switch CLI:

```bash
configure terminal

# Configure SSH access
crypto key generate rsa modulus 2048
ip ssh version 2

# Create admin user
username arista privilege 15 secret YourPassword123

# Enable SSH on VTY lines
line vty
 transport input ssh
 login local
exit

# Save configuration
write memory
```

### Required Network Settings

- **SSH must be enabled** (not Telnet)
- **Username/password authentication required**
- **Privilege level 15** recommended for full functionality
- **Management interface** reachable from your workstation

## Common Issues & Solutions

### Connection Timeouts

- Ensure your workstation has network connectivity to the switch IP
- Check firewall rules allow SSH (port 22) access
- Verify SSH service is running on the switch

### Authentication Failures

- Verify username and password are correct
- Ensure user account has privilege level 15 for full command support
- Default admin credentials may vary by deployment

## Production Deployment

For production environments, consider these security enhancements:

1. **Use HTTPS** with SSL certificates
2. **Implement authentication** for the web dashboard
3. **Use environment variables** for sensitive data
4. **Set up logging** and monitoring
5. **Restrict access** via firewall rules

Example production command:
```bash
gunicorn -w 4 -b 0.0.0.0:5002 app:app
```

## Next Steps

- Explore the dashboard to view switch information
- Monitor interface statistics and routing protocols
- Export reports for documentation and analysis
- Use custom commands for advanced troubleshooting
