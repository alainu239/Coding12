# Arista Switch Network Management & Monitoring Web Application

A comprehensive web-based application for managing and monitoring Arista switches via SSH. Monitor switch status, interface statistics, BGP/OSPF routing protocols, hardware health, system logs, and perform configuration backups.

## Features

- **Multi-Switch Management**: Connect to multiple Arista switches simultaneously
- **Real-Time Monitoring**: Interface status, traffic counters, error rates
- **Routing Protocol Status**: BGP peers, OSPF neighbors, ECMP paths
- **Hardware Health**: Temperature, fan speeds, power supply status
- **Configuration Management**: Backup configs, show running config, CLI commands
- **System Logs**: Event monitoring and troubleshooting
- **Export Capabilities**: Download reports in CSV/JSON formats
- **Command Execution**: Run custom CLI commands via SSH

## Quick Start

1. Install dependencies: `pip install -r requirements.txt`
2. Run the application: `python app.py`
3. Access dashboard at: http://localhost:5002

## Requirements

- Python 3.8+
- Netmiko library for SSH automation
- Network access to Arista switch management interfaces
- Admin credentials with appropriate privileges
