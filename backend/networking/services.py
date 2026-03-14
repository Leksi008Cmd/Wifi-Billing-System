"""MikroTik API integration services"""

import librouteros
from librouteros import connect
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class MikroTikAPI:
    """MikroTik RouterOS API integration"""
    
    def __init__(self, router):
        self.router = router
        self.connection = None
        
    def _connect(self):
        """Establish connection to MikroTik router"""
        try:
            self.connection = connect(
                host=str(self.router.ip_address),
                username=self.router.username,
                password=self.router.password,
                port=self.router.api_port
            )
            return True
        except Exception as e:
            logger.error(f"Failed to connect to router {self.router.name}: {str(e)}")
            raise Exception(f"Connection failed: {str(e)}")
    
    def _disconnect(self):
        """Close connection to MikroTik router"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def _execute_command(self, path, **kwargs):
        """Execute command on MikroTik router"""
        try:
            if not self.connection:
                self._connect()
            
            result = self.connection.path(path).select(**kwargs)
            return result
        except Exception as e:
            logger.error(f"Command execution failed: {str(e)}")
            raise
        finally:
            self._disconnect()
    
    def test_connection(self):
        """Test connection to router"""
        try:
            self._connect()
            return True
        except:
            return False
    
    def get_router_info(self):
        """Get router system information"""
        try:
            # Get system resource info
            resources = self._execute_command('/system/resource/print')[0]
            
            # Get system identity
            identity = self._execute_command('/system/identity/print')[0]
            
            info = {
                'version': resources.get('version', ''),
                'board_name': resources.get('board-name', ''),
                'serial_number': resources.get('serial-number', ''),
                'uptime': resources.get('uptime', 0),
                'cpu_load': resources.get('cpu-load', 0),
                'memory_usage': self._calculate_memory_usage(resources),
                'identity': identity.get('name', '')
            }
            
            return info
        except Exception as e:
            logger.error(f"Failed to get router info: {str(e)}")
            return {}
    
    def _calculate_memory_usage(self, resources):
        """Calculate memory usage percentage"""
        try:
            total_memory = resources.get('total-memory', 0)
            free_memory = resources.get('free-memory', 0)
            if total_memory > 0:
                used_memory = total_memory - free_memory
                return int((used_memory / total_memory) * 100)
        except:
            pass
        return 0
    
    def create_hotspot_user(self, username, password, plan):
        """Create hotspot user with plan limits"""
        try:
            # Create user
            user_data = {
                'name': username,
                'password': password,
                'profile': plan.name,
                'comment': f'WiFi Billing User - {plan.name}'
            }
            
            self._execute_command('/ip/hotspot/user/add', **user_data)
            
            logger.info(f"Created hotspot user: {username}")
            return True
        except Exception as e:
            logger.error(f"Failed to create hotspot user {username}: {str(e)}")
            raise
    
    def remove_hotspot_user(self, username):
        """Remove hotspot user"""
        try:
            users = self._execute_command('/ip/hotspot/user/print', name=username)
            if users:
                user_id = users[0]['.id']
                self._execute_command('/ip/hotspot/user/remove', **{'.id': user_id})
                logger.info(f"Removed hotspot user: {username}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove hotspot user {username}: {str(e)}")
            raise
    
    def create_hotspot_profile(self, profile):
        """Create hotspot profile"""
        try:
            profile_data = {
                'name': profile.name,
                'hotspot-address': self.router.ip_address,
                'dns-name': profile.dns_name or '',
                'html-directory': profile.html_directory or 'hotspot',
                'rate-limit': profile.rate_limit or '',
                'session-timeout': profile.session_timeout,
                'idle-timeout': profile.idle_timeout,
                'keepalive-timeout': profile.keepalive_timeout,
            }
            
            # Check if profile already exists
            existing = self._execute_command('/ip/hotspot/user/profile/print', name=profile.name)
            if existing:
                # Update existing profile
                profile_id = existing[0]['.id']
                self._execute_command('/ip/hotspot/user/profile/set', 
                                    **{'.id': profile_id, **profile_data})
            else:
                # Create new profile
                self._execute_command('/ip/hotspot/user/profile/add', **profile_data)
            
            logger.info(f"Created/updated hotspot profile: {profile.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create hotspot profile {profile.name}: {str(e)}")
            raise
    
    def set_bandwidth_limit(self, session, bandwidth_profile):
        """Set bandwidth limit for user session"""
        try:
            # Create queue for user
            queue_data = {
                'name': f"queue_{session.username}",
                'target': session.user_ip,
                'max-limit': f"{bandwidth_profile.download_limit}/{bandwidth_profile.upload_limit}",
                'burst-limit': bandwidth_profile.burst_limit or '',
                'burst-threshold': bandwidth_profile.burst_threshold or '',
                'burst-time': bandwidth_profile.burst_time or '',
                'priority': str(bandwidth_profile.priority),
                'comment': f"WiFi Billing - {session.username}"
            }
            
            # Check if queue already exists
            existing = self._execute_command('/queue/simple/print', 
                                          name=f"queue_{session.username}")
            if existing:
                # Update existing queue
                queue_id = existing[0]['.id']
                self._execute_command('/queue/simple/set', 
                                    **{'.id': queue_id, **queue_data})
            else:
                # Create new queue
                self._execute_command('/queue/simple/add', **queue_data)
            
            logger.info(f"Set bandwidth limit for {session.username}: {bandwidth_profile.download_limit}/{bandwidth_profile.upload_limit}")
            return True
        except Exception as e:
            logger.error(f"Failed to set bandwidth limit for {session.username}: {str(e)}")
            raise
    
    def remove_bandwidth_limit(self, username):
        """Remove bandwidth limit for user"""
        try:
            queue_name = f"queue_{username}"
            queues = self._execute_command('/queue/simple/print', name=queue_name)
            if queues:
                queue_id = queues[0]['.id']
                self._execute_command('/queue/simple/remove', **{'.id': queue_id})
                logger.info(f"Removed bandwidth limit for user: {username}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove bandwidth limit for {username}: {str(e)}")
            raise
    
    def disconnect_user(self, session):
        """Disconnect user from hotspot"""
        try:
            # Find active user session
            users = self._execute_command('/ip/hotspot/active/print', 
                                        user=session.username,
                                        address=session.user_ip)
            if users:
                user_id = users[0]['.id']
                self._execute_command('/ip/hotspot/active/remove', **{'.id': user_id})
                logger.info(f"Disconnected user: {session.username}")
            return True
        except Exception as e:
            logger.error(f"Failed to disconnect user {session.username}: {str(e)}")
            raise
    
    def get_active_users(self):
        """Get list of active hotspot users"""
        try:
            users = self._execute_command('/ip/hotspot/active/print')
            return users
        except Exception as e:
            logger.error(f"Failed to get active users: {str(e)}")
            return []
    
    def get_hotspot_statistics(self):
        """Get hotspot statistics"""
        try:
            stats = {}
            
            # Get active users count
            active_users = self._execute_command('/ip/hotspot/active/print')
            stats['active_users'] = len(active_users)
            
            # Get hotspot server info
            servers = self._execute_command('/ip/hotspot/print')
            if servers:
                stats['servers'] = len(servers)
            
            # Get user profiles count
            profiles = self._execute_command('/ip/hotspot/user/profile/print')
            stats['profiles'] = len(profiles)
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get hotspot statistics: {str(e)}")
            return {}
    
    def create_ip_pool(self, pool):
        """Create IP pool"""
        try:
            pool_data = {
                'name': pool.name,
                'ranges': f"{pool.start_ip}-{pool.end_ip}",
                'comment': f"WiFi Billing IP Pool - {pool.network}"
            }
            
            # Check if pool already exists
            existing = self._execute_command('/ip/pool/print', name=pool.name)
            if existing:
                # Update existing pool
                pool_id = existing[0]['.id']
                self._execute_command('/ip/pool/set', **{'.id': pool_id, **pool_data})
            else:
                # Create new pool
                self._execute_command('/ip/pool/add', **pool_data)
            
            logger.info(f"Created/updated IP pool: {pool.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create IP pool {pool.name}: {str(e)}")
            raise
    
    def get_dhcp_leases(self):
        """Get DHCP leases"""
        try:
            leases = self._execute_command('/ip/dhcp-server/lease/print')
            return leases
        except Exception as e:
            logger.error(f"Failed to get DHCP leases: {str(e)}")
            return []
    
    def reboot(self):
        """Reboot the router"""
        try:
            self._execute_command('/system/reboot')
            logger.info(f"Router {self.router.name} reboot initiated")
            return True
        except Exception as e:
            logger.error(f"Failed to reboot router {self.router.name}: {str(e)}")
            raise
    
    def get_interface_traffic(self, interface_name):
        """Get interface traffic statistics"""
        try:
            interfaces = self._execute_command('/interface/print', name=interface_name)
            if interfaces:
                interface = interfaces[0]
                return {
                    'rx_byte': interface.get('rx-byte', 0),
                    'tx_byte': interface.get('tx-byte', 0),
                    'rx_packet': interface.get('rx-packet', 0),
                    'tx_packet': interface.get('tx-packet', 0),
                }
        except Exception as e:
            logger.error(f"Failed to get interface traffic: {str(e)}")
        return None
    
    def create_firewall_rule(self, rule_data):
        """Create firewall rule"""
        try:
            self._execute_command('/ip/firewall/filter/add', **rule_data)
            logger.info(f"Created firewall rule: {rule_data.get('comment', 'No comment')}")
            return True
        except Exception as e:
            logger.error(f"Failed to create firewall rule: {str(e)}")
            raise
    
    def get_system_log(self, lines=100):
        """Get system log entries"""
        try:
            logs = self._execute_command('/log/print', count=f"{lines}")
            return logs
        except Exception as e:
            logger.error(f"Failed to get system log: {str(e)}")
            return []
