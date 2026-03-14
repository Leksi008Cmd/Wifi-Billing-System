from rest_framework import serializers
from .models import (
    Router, IPPool, HotspotProfile, BandwidthProfile, FUPPolicy,
    RADIUSConfig, RoamingGroup, HotspotSession, NetworkLog
)


class RouterSerializer(serializers.ModelSerializer):
    """Router serializer"""
    status_display = serializers.SerializerMethodField()
    router_type_display = serializers.SerializerMethodField()
    uptime_display = serializers.SerializerMethodField()
    memory_usage_display = serializers.SerializerMethodField()

    class Meta:
        model = Router
        fields = [
            'id', 'name', 'router_type', 'router_type_display',
            'ip_address', 'port', 'username', 'api_port',
            'location', 'description', 'status', 'status_display',
            'last_seen', 'version', 'model', 'serial_number',
            'uptime_seconds', 'uptime_display', 'cpu_load',
            'memory_usage', 'memory_usage_display', 'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def get_status_display(self, obj):
        return dict(Router.STATUS_CHOICES).get(obj.status, obj.status)

    def get_router_type_display(self, obj):
        return dict(Router.ROUTER_TYPES).get(obj.router_type, obj.router_type)

    def get_uptime_display(self, obj):
        if obj.uptime_seconds:
            days = obj.uptime_seconds // 86400
            hours = (obj.uptime_seconds % 86400) // 3600
            minutes = (obj.uptime_seconds % 3600) // 60
            return f"{days}d {hours}h {minutes}m"
        return "N/A"

    def get_memory_usage_display(self, obj):
        return f"{obj.memory_usage}%"


class IPPoolSerializer(serializers.ModelSerializer):
    """IP pool serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')
    router_ip = serializers.ReadOnlyField(source='router.ip_address')
    cidr = serializers.ReadOnlyField()
    total_ips = serializers.SerializerMethodField()
    usage_stats = serializers.SerializerMethodField()

    class Meta:
        model = IPPool
        fields = [
            'id', 'name', 'router', 'router_name', 'router_ip',
            'network', 'netmask', 'cidr', 'start_ip', 'end_ip',
            'gateway', 'dns_servers', 'lease_time', 'is_active',
            'description', 'total_ips', 'usage_stats',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_total_ips(self, obj):
        """Calculate total IPs in range"""
        try:
            import ipaddress
            start_ip = ipaddress.IPv4Address(obj.start_ip)
            end_ip = ipaddress.IPv4Address(obj.end_ip)
            return int(end_ip) - int(start_ip) + 1
        except:
            return 0

    def get_usage_stats(self, obj):
        """Get IP pool usage statistics"""
        from .models import HotspotSession
        
        total_ips = self.get_total_ips(obj)
        active_sessions = HotspotSession.objects.filter(
            router=obj.router,
            user_ip__gte=obj.start_ip,
            user_ip__lte=obj.end_ip,
            status__in=['authenticated', 'idle', 'active']
        ).count()
        
        usage_percentage = (active_sessions / total_ips) * 100 if total_ips > 0 else 0
        
        return {
            'active_ips': active_sessions,
            'available_ips': total_ips - active_sessions,
            'usage_percentage': round(usage_percentage, 2)
        }


class HotspotProfileSerializer(serializers.ModelSerializer):
    """Hotspot profile serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')
    router_ip = serializers.ReadOnlyField(source='router.ip_address')

    class Meta:
        model = HotspotProfile
        fields = [
            'id', 'name', 'router', 'router_name', 'router_ip',
            'login_page', 'status_page', 'advertise_page',
            'dns_name', 'html_directory', 'http_proxy',
            'http_proxy_port', 'smtp_server', 'rate_limit',
            'session_timeout', 'idle_timeout', 'keepalive_timeout',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class BandwidthProfileSerializer(serializers.ModelSerializer):
    """Bandwidth profile serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')
    priority_display = serializers.SerializerMethodField()

    class Meta:
        model = BandwidthProfile
        fields = [
            'id', 'name', 'router', 'router_name',
            'upload_limit', 'download_limit', 'burst_limit',
            'burst_threshold', 'burst_time', 'priority',
            'priority_display', 'is_active', 'description',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_priority_display(self, obj):
        return f"Priority {obj.priority} (8=lowest, 1=highest)"


class FUPPolicySerializer(serializers.ModelSerializer):
    """FUP policy serializer"""
    formatted_data_limit = serializers.SerializerMethodField()
    formatted_throttle_speed = serializers.SerializerMethodField()

    class Meta:
        model = FUPPolicy
        fields = [
            'id', 'name', 'data_limit_mb', 'formatted_data_limit',
            'reset_period', 'throttle_speed', 'formatted_throttle_speed',
            'block_after_limit', 'notification_threshold',
            'is_active', 'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_formatted_data_limit(self, obj):
        if obj.data_limit_mb >= 1024:
            return f"{obj.data_limit_mb / 1024:.1f} GB"
        return f"{obj.data_limit_mb} MB"

    def get_formatted_throttle_speed(self, obj):
        return obj.throttle_speed


class RADIUSConfigSerializer(serializers.ModelSerializer):
    """RADIUS configuration serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')

    class Meta:
        model = RADIUSConfig
        fields = [
            'id', 'name', 'router', 'router_name', 'radius_server',
            'auth_port', 'acct_port', 'shared_secret',
            'timeout', 'retries', 'is_active', 'description',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {
            'shared_secret': {'write_only': True}
        }


class RoamingGroupSerializer(serializers.ModelSerializer):
    """Roaming group serializer"""
    router_count = serializers.SerializerMethodField()
    routers = serializers.SerializerMethodField()

    class Meta:
        model = RoamingGroup
        fields = [
            'id', 'name', 'router_count', 'routers',
            'allow_inter_site', 'max_concurrent_sessions',
            'is_active', 'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_router_count(self, obj):
        return obj.routers.count()

    def get_routers(self, obj):
        routers = obj.routers.all()
        return RouterSerializer(routers, many=True).data


class HotspotSessionSerializer(serializers.ModelSerializer):
    """Hotspot session serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')
    router_ip = serializers.ReadOnlyField(source='router.ip_address')
    is_active = serializers.ReadOnlyField()
    total_bytes = serializers.ReadOnlyField()
    total_packets = serializers.ReadOnlyField()
    session_duration = serializers.SerializerMethodField()
    data_usage_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = HotspotSession
        fields = [
            'id', 'session_id', 'router', 'router_name', 'router_ip',
            'username', 'user_ip', 'user_mac', 'login_time',
            'idle_time', 'logout_time', 'session_time',
            'session_duration', 'bytes_in', 'bytes_out',
            'total_bytes', 'data_usage_display', 'packets_in',
            'packets_out', 'total_packets', 'status',
            'status_display', 'limit_bytes_in', 'limit_bytes_out',
            'limit_uptime', 'is_active', 'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'session_id', 'created_at', 'updated_at']

    def get_session_duration(self, obj):
        if obj.session_time:
            total_seconds = obj.session_time.total_seconds()
            hours = int(total_seconds // 3600)
            minutes = int((total_seconds % 3600) // 60)
            seconds = int(total_seconds % 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return "N/A"

    def get_data_usage_display(self, obj):
        """Format data usage in human readable format"""
        total_bytes = obj.total_bytes
        
        if total_bytes >= 1073741824:  # GB
            return f"{total_bytes / 1073741824:.2f} GB"
        elif total_bytes >= 1048576:  # MB
            return f"{total_bytes / 1048576:.2f} MB"
        elif total_bytes >= 1024:  # KB
            return f"{total_bytes / 1024:.2f} KB"
        else:
            return f"{total_bytes} B"

    def get_status_display(self, obj):
        return dict(HotspotSession.STATUS_CHOICES).get(obj.status, obj.status)


class NetworkLogSerializer(serializers.ModelSerializer):
    """Network log serializer"""
    router_name = serializers.ReadOnlyField(source='router.name')
    level_display = serializers.SerializerMethodField()
    operation_type_display = serializers.SerializerMethodField()
    formatted_timestamp = serializers.SerializerMethodField()

    class Meta:
        model = NetworkLog
        fields = [
            'id', 'router', 'router_name', 'level', 'level_display',
            'operation_type', 'operation_type_display', 'message',
            'details', 'user_ip', 'user_mac', 'username',
            'timestamp', 'formatted_timestamp'
        ]
        read_only_fields = ['id', 'timestamp']

    def get_level_display(self, obj):
        return dict(NetworkLog.LOG_LEVELS).get(obj.level, obj.level)

    def get_operation_type_display(self, obj):
        return dict(NetworkLog.OPERATION_TYPES).get(obj.operation_type, obj.operation_type)

    def get_formatted_timestamp(self, obj):
        return obj.timestamp.strftime('%Y-%m-%d %H:%M:%S')


class RouterInfoSerializer(serializers.Serializer):
    """Router information serializer"""
    version = serializers.CharField()
    board_name = serializers.CharField()
    serial_number = serializers.CharField()
    uptime = serializers.IntegerField()
    cpu_load = serializers.IntegerField()
    memory_usage = serializers.IntegerField()
    identity = serializers.CharField()


class HotspotStatsSerializer(serializers.Serializer):
    """Hotspot statistics serializer"""
    active_users = serializers.IntegerField()
    servers = serializers.IntegerField()
    profiles = serializers.IntegerField()


class NetworkStatsSerializer(serializers.Serializer):
    """Network statistics serializer"""
    total_sessions = serializers.IntegerField()
    active_sessions = serializers.IntegerField()
    today_sessions = serializers.IntegerField()
    month_sessions = serializers.IntegerField()
    average_session_duration = serializers.FloatField()
    total_data_transferred = serializers.IntegerField()
    by_status = serializers.DictField()


class NetworkDashboardStatsSerializer(serializers.Serializer):
    """Network dashboard statistics serializer"""
    routers = serializers.DictField()
    sessions = serializers.DictField()
    ip_pools = serializers.DictField()
    bandwidth_profiles = serializers.DictField()
    fup_policies = serializers.DictField()
    recent_logs = serializers.IntegerField()
