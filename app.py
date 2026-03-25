from flask import Flask, render_template, request, jsonify, send_file
import netmiko
from netmiko import ConnectHandler, NetmikoTimeoutException, NetmikoAuthenticationException
from datetime import datetime
import json
import io
import csv
import re

app = Flask(__name__)

# In-memory storage for switch connections (use database in production)
arista_switches = {}

class AristaSwitch:
    """Handler for Arista switch operations via SSH"""
    
    def __init__(self, ip, username, password, device_type='arista_eos', **kwargs):
        self.ip = ip
        self.username = username
        self.password = password
        self.device_type = 'arista_eos' if not kwargs.get('device_type') else kwargs['device_type']
        self.connection = None
        
    def connect(self):
        """Establish SSH connection to Arista switch"""
        try:
            self.connection = ConnectHandler(
                device_type=self.device_type,
                hostname=self.ip,
                username=self.username,
                password=self.password,
                timeout=30,
                session_log=None,
                **kwargs
            )
            # Test connection by running a basic command
            self.connection.send_command('show version', expect_string=r'#')
            return True
        except (NetmikoTimeoutException, NetmikoAuthenticationException) as e:
            print(f"Connection failed for {self.ip}: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error connecting to {self.ip}: {e}")
            return False
    
    def disconnect(self):
        """Close SSH connection"""
        if self.connection:
            try:
                self.connection.disconnect()
            except:
                pass
    
    def get_system_info(self):
        """Get basic system information"""
        try:
            version_output = self.connection.send_command('show version')
            hostname = self.connection.send_command('show running-config | include hostname', 
                                                   expect_string=r'hostname')
            
            # Parse output
            info = {
                'ip': self.ip,
                'model': 'Unknown',
                'serial_number': 'N/A',
                'uptime_seconds': 0,
                'uptime_formatted': 'Unknown',
                'software_version': 'Unknown',
                'hardware_revision': 'Unknown',
                'mac_address': 'N/A'
            }
            
            for line in version_output.split('\n'):
                if 'Model:' in line:
                    info['model'] = line.split('Model:')[1].strip()
                elif 'Serial Number:' in line:
                    info['serial_number'] = line.split('Serial Number:')[1].strip()
                elif 'Software image file' in line:
                    info['software_version'] = line.split('Software image file')[1].split('\n')[0].strip()
                elif 'Hardware Revision:' in line:
                    info['hardware_revision'] = line.split('Hardware Revision:')[1].strip()
            
            # Get uptime from show system uptime command
            try:
                uptime_output = self.connection.send_command('show system uptime')
                for line in uptime_output.split('\n'):
                    if 'uptime' in line.lower():
                        info['uptime_formatted'] = line.strip().split(':')[-1].strip()
                        break
                
                # Parse seconds from uptime string (format: "X days, Y hours, Z minutes")
                uptime_str = info['uptime_formatted']
                info['uptime_seconds'] = self._parse_uptime(uptime_str)
            except:
                pass
            
            try:
                mac_output = self.connection.send_command('show system mac-address')
                for line in mac_output.split('\n'):
                    if 'System MAC Address:' in line:
                        info['mac_address'] = line.split('System MAC Address:')[1].strip()
                        break
            except:
                pass
            
            return info
        except Exception as e:
            return {'error': f'Failed to get system info: {str(e)}'}
    
    def _parse_uptime(self, uptime_str):
        """Parse uptime string to seconds"""
        try:
            total_seconds = 0
            
            # Extract days
            days_match = re.search(r'(\d+)\s+days?', uptime_str)
            if days_match:
                total_seconds += int(days_match.group(1)) * 86400
            
            # Extract hours
            hours_match = re.search(r'(\d+)\s+hours?', uptime_str)
            if hours_match:
                total_seconds += int(hours_match.group(1)) * 3600
            
            # Extract minutes
            mins_match = re.search(r'(\d+)\s+minutes?', uptime_str)
            if mins_match:
                total_seconds += int(mins_match.group(1)) * 60
            
            return total_seconds
        except:
            return 0
    
    def get_interface_status(self):
        """Get interface status and statistics"""
        try:
            # Get interface summary
            interfaces = self.connection.send_command('show ip interface brief')
            
            # Parse the output into structured data
            parsed_interfaces = []
            lines = interfaces.split('\n')[2:]  # Skip header
            
            for line in lines:
                if line.strip() and not line.startswith('Interface'):
                    parts = line.split()
                    if len(parts) >= 3:
                        interface_name = parts[0]
                        ip_address = parts[1] if parts[1] != 'unassigned' else ''
                        status = parts[2]
                        
                        # Get detailed stats for this interface
                        try:
                            detail_output = self.connection.send_command(f'show interfaces {interface_name}')
                            
                            # Parse counters
                            rx_bytes = 0
                            tx_bytes = 0
                            rx_errors = 0
                            tx_errors = 0
                            
                            for detail_line in detail_output.split('\n'):
                                if 'input bytes' in detail_line.lower():
                                    match = re.search(r'(\d+)', detail_line)
                                    if match:
                                        rx_bytes = int(match.group(1))
                                elif 'output bytes' in detail_line.lower():
                                    match = re.search(r'(\d+)', detail_line)
                                    if match:
                                        tx_bytes = int(match.group(1))
                                elif 'input errors' in detail_line.lower():
                                    match = re.search(r'(\d+)', detail_line)
                                    if match:
                                        rx_errors = int(match.group(1))
                                elif 'output errors' in detail_line.lower():
                                    match = re.search(r'(\d+)', detail_line)
                                    if match:
                                        tx_errors = int(match.group(1))
                            
                            parsed_interfaces.append({
                                'interface': interface_name,
                                'ip_address': ip_address,
                                'status': status,
                                'rx_bytes': rx_bytes,
                                'tx_bytes': tx_bytes,
                                'rx_errors': rx_errors,
                                'tx_errors': tx_errors
                            })
                        except:
                            parsed_interfaces.append({
                                'interface': interface_name,
                                'ip_address': ip_address,
                                'status': status,
                                'rx_bytes': 0,
                                'tx_bytes': 0,
                                'rx_errors': 0,
                                'tx_errors': 0
                            })
            
            return {
                'interfaces': parsed_interfaces,
                'count': len(parsed_interfaces)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_bgp_peers(self):
        """Get BGP peer status"""
        try:
            output = self.connection.send_command('show ip bgp summary')
            
            peers = []
            lines = output.split('\n')[2:]  # Skip header
            
            for line in lines:
                if line.strip() and not line.startswith('Neighbor'):
                    parts = line.split()
                    if len(parts) >= 8:
                        peer_ip = parts[0]
                        as_number = parts[1]
                        state = parts[-2]  # State field
                        uptime = parts[-1]
                        
                        peers.append({
                            'peer_ip': peer_ip,
                            'as_number': as_number,
                            'state': state,
                            'uptime': uptime
                        })
            
            return {
                'peers': peers,
                'count': len(peers)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_ospf_neighbors(self):
        """Get OSPF neighbor information"""
        try:
            output = self.connection.send_command('show ip ospf neighbor')
            
            neighbors = []
            lines = output.split('\n')[2:]  # Skip header
            
            for line in lines:
                if line.strip() and not line.startswith('OSPF'):
                    parts = line.split()
                    if len(parts) >= 4:
                        router_id = parts[0]
                        interface = parts[1]
                        neighbor_ip = parts[2]
                        state = parts[3]
                        
                        neighbors.append({
                            'router_id': router_id,
                            'interface': interface,
                            'neighbor_ip': neighbor_ip,
                            'state': state
                        })
            
            return {
                'neighbors': neighbors,
                'count': len(neighbors)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_hardware_status(self):
        """Get hardware health status (temp, fans, power supplies)"""
        try:
            # Temperature sensors
            temp_output = self.connection.send_command('show environment temperature')
            temperatures = []
            
            for line in temp_output.split('\n'):
                if line.strip() and not line.startswith('Temp'):
                    parts = line.split()
                    if len(parts) >= 3:
                        sensor_name = parts[0]
                        status = parts[1]
                        reading = parts[-1].rstrip('C') if 'C' in parts[-1] else parts[-1]
                        
                        temperatures.append({
                            'sensor': sensor_name,
                            'status': status,
                            'reading_celsius': float(reading) if re.match(r'\d+\.?\d*', reading) else 0.0
                        })
            
            # Fan speeds
            fan_output = self.connection.send_command('show environment fans')
            fans = []
            
            for line in fan_output.split('\n'):
                if line.strip() and not line.startswith('Fan'):
                    parts = line.split()
                    if len(parts) >= 3:
                        fan_name = parts[0]
                        status = parts[1]
                        rpm = parts[-1]
                        
                        fans.append({
                            'fan': fan_name,
                            'status': status,
                            'rpm': int(rpm) if re.match(r'\d+', rpm) else 0
                        })
            
            # Power supplies
            psu_output = self.connection.send_command('show environment power-supply')
            power_supplies = []
            
            for line in psu_output.split('\n'):
                if line.strip() and not line.startswith('Power'):
                    parts = line.split()
                    if len(parts) >= 3:
                        psu_name = parts[0]
                        status = parts[1]
                        voltage = parts[-1].rstrip('V') if 'V' in parts[-1] else parts[-1]
                        
                        power_supplies.append({
                            'power_supply': psu_name,
                            'status': status,
                            'voltage': float(voltage) if re.match(r'\d+\.?\d*', voltage) else 0.0
                        })
            
            return {
                'temperatures': temperatures,
                'fans': fans,
                'power_supplies': power_supplies
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_running_config(self):
        """Get full running configuration"""
        try:
            config = self.connection.send_command('show running-config')
            
            # Save to temporary file for download
            output = io.StringIO(config)
            output.name = f'config_{self.ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
            
            return {
                'config': config,
                'output_stream': output.getvalue()
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_system_logs(self):
        """Get system event logs"""
        try:
            # Get recent log entries
            log_output = self.connection.send_command('show logging | tail 100')
            
            entries = []
            for line in log_output.split('\n'):
                if line.strip():
                    entries.append({
                        'timestamp': '',
                        'message': line.strip()
                    })
            
            return {
                'entries': entries,
                'count': len(entries)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def run_command(self, command):
        """Run arbitrary CLI command"""
        try:
            output = self.connection.send_command(command)
            
            # Try to format as JSON if possible
            try:
                parsed_output = json.loads(output)
                return {
                    'output': output,
                    'parsed': True,
                    'data': parsed_output
                }
            except json.JSONDecodeError:
                return {
                    'output': output,
                    'parsed': False,
                    'raw': True
                }
        except Exception as e:
            return {'error': str(e)}

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/api/add-switch', methods=['POST'])
def add_switch():
    """Add a new Arista switch to the inventory"""
    data = request.json
    
    if not all([data.get('ip'), data.get('username'), data.get('password')]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    switch = AristaSwitch(
        ip=data['ip'],
        username=data['username'],
        password=data['password']
    )
    
    if switch.connect():
        arista_switches[data['ip']] = {
            'switch': switch,
            'added_at': datetime.now().isoformat()
        }
        return jsonify({'success': True, 'message': f'Switch {data["ip"]} added successfully'})
    else:
        return jsonify({'error': 'Failed to connect to Arista switch'}), 400

@app.route('/api/switches')
def list_switches():
    """List all connected switches"""
    return jsonify({
        'switches': [
            {
                'ip': ip,
                'added_at': data['added_at'],
                'status': 'connected' if data['switch'].connection else 'disconnected'
            }
            for ip, data in arista_switches.items()
        ]
    })

@app.route('/api/<ip>/system-info')
def get_system_info(ip):
    """Get system information"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    info = arista_switches[ip]['switch'].get_system_info()
    
    # Format uptime
    if isinstance(info, dict) and 'uptime_seconds' in info:
        seconds = info['uptime_seconds']
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        
        if days > 0:
            info['uptime_formatted'] = f"{days}d {hours}h {minutes}m"
    
    return jsonify(info)

@app.route('/api/<ip>/interface-status')
def get_interface_status(ip):
    """Get interface status and statistics"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    interfaces = arista_switches[ip]['switch'].get_interface_status()
    
    # Export to CSV for download
    output_csv = []
    output_csv.append(['INTERFACE', 'IP_ADDRESS', 'STATUS', 'RX_BYTES', 'TX_BYTES', 'RX_ERRORS', 'TX_ERRORS'])
    
    if 'interfaces' in interfaces and interfaces['interfaces']:
        for iface in interfaces['interfaces']:
            output_csv.append([
                iface.get('interface'),
                iface.get('ip_address'),
                iface.get('status'),
                iface.get('rx_bytes'),
                iface.get('tx_bytes'),
                iface.get('rx_errors'),
                iface.get('tx_errors')
            ])
    
    # Write CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(output_csv)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'interfaces_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/<ip>/bgp-peers')
def get_bgp_peers(ip):
    """Get BGP peer status"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    bgp = arista_switches[ip]['switch'].get_bgp_peers()
    
    # Export to CSV for download
    output_csv = []
    output_csv.append(['PEER_IP', 'AS_NUMBER', 'STATE', 'UPTIME'])
    
    if 'peers' in bgp and bgp['peers']:
        for peer in bgp['peers']:
            output_csv.append([peer.get('peer_ip'), peer.get('as_number'), peer.get('state'), peer.get('uptime')])
    
    # Write CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(output_csv)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'bgp_peers_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/<ip>/ospf-neighbors')
def get_ospf_neighbors(ip):
    """Get OSPF neighbor information"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    ospf = arista_switches[ip]['switch'].get_ospf_neighbors()
    
    # Export to CSV for download
    output_csv = []
    output_csv.append(['ROUTER_ID', 'INTERFACE', 'NEIGHBOR_IP', 'STATE'])
    
    if 'neighbors' in ospf and ospf['neighbors']:
        for neighbor in ospf['neighbors']:
            output_csv.append([neighbor.get('router_id'), neighbor.get('interface'), 
                             neighbor.get('neighbor_ip'), neighbor.get('state')])
    
    # Write CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(output_csv)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'ospf_neighbors_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/<ip>/hardware-status')
def get_hardware_status(ip):
    """Get hardware health status"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    hardware = arista_switches[ip]['switch'].get_hardware_status()
    
    # Export to CSV for download
    output_csv = []
    output_csv.append(['TYPE', 'NAME', 'STATUS', 'READING'])
    
    if 'temperatures' in hardware and hardware['temperatures']:
        for temp in hardware['temperatures']:
            output_csv.append(['TEMPERATURE', temp.get('sensor'), temp.get('status'), f"{temp.get('reading_celsius')}°C"])
    
    if 'fans' in hardware and hardware['fans']:
        for fan in hardware['fans']:
            output_csv.append(['FAN', fan.get('fan'), fan.get('status'), f"{fan.get('rpm')} RPM"])
    
    if 'power_supplies' in hardware and hardware['power_supplies']:
        for psu in hardware['power_supplies']:
            output_csv.append(['POWER_SUPPLY', psu.get('power_supply'), psu.get('status'), f"{psu.get('voltage')}V"])
    
    # Write CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(output_csv)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'hardware_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/<ip>/running-config')
def get_running_config(ip):
    """Get running configuration"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    config_data = arista_switches[ip]['switch'].get_running_config()
    
    if 'error' in config_data:
        return jsonify(config_data), 500
    
    # Save to temporary file for download
    output = io.StringIO(config_data['config'])
    output.name = f'config_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/plain',
        as_attachment=True,
        download_name=output.name
    )

@app.route('/api/<ip>/system-logs')
def get_system_logs(ip):
    """Get system event logs"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    logs = arista_switches[ip]['switch'].get_system_logs()
    
    # Export to CSV for download
    output_csv = []
    output_csv.append(['TIMESTAMP', 'MESSAGE'])
    
    if 'entries' in logs and logs['entries']:
        for entry in logs['entries']:
            output_csv.append([entry.get('timestamp'), entry.get('message')])
    
    # Write CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(output_csv)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'system_logs_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/<ip>/command')
def run_command(ip):
    """Run arbitrary CLI command"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    command = request.args.get('cmd', '')
    
    if not command:
        return jsonify({'error': 'No command provided'}), 400
    
    result = arista_switches[ip]['switch'].run_command(command)
    
    return jsonify(result)

@app.route('/api/<ip>/disconnect')
def disconnect_switch(ip):
    """Disconnect from switch"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    arista_switches[ip]['switch'].disconnect()
    del arista_switches[ip]
    
    return jsonify({'success': True, 'message': f'Disconnected from {ip}'})

@app.route('/api/<ip>/refresh')
def refresh_switch_data(ip):
    """Refresh all data for a switch"""
    if ip not in arista_switches:
        return jsonify({'error': 'Switch not found'}), 404
    
    switch = arista_switches[ip]['switch']
    
    # Check connection and reconnect if needed
    if not switch.connection or not switch.connect():
        return jsonify({'error': f'Failed to connect to {ip}'}), 400
    
    system_info = switch.get_system_info()
    interface_status = switch.get_interface_status()
    bgp_peers = switch.get_bgp_peers()
    ospf_neighbors = switch.get_ospf_neighbors()
    hardware_status = switch.get_hardware_status()
    
    return jsonify({
        'system_info': system_info,
        'interface_status': interface_status,
        'bgp_peers': bgp_peers,
        'ospf_neighbors': ospf_neighbors,
        'hardware_status': hardware_status
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
