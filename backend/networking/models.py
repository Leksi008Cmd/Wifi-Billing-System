from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
import uuid


class Router(models.Model):
    """Network routers (MikroTik, etc.)"""
    STATUS_CHOICES = [
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('maintenance', 'Maintenance'),
        ('error', 'Error'),
    ]
    
    ROUTER_TYPES = [
        ('mikrotik', 'MikroTik'),
        ('ubiquiti', 'Ubiquiti'),
        ('cisco', 'Cisco'),
        ('openwrt', 'OpenWRT'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    router_type = models.CharField(max_length=10, choices=ROUTER_TYPES, default='mikrotik')
    ip_address = models.GenericIPAddressField()
    port = models.PositiveIntegerField(default=8728)
    username = models.CharField(max_length=50)
    password = models.CharField(max_length=100)  # In production, encrypt this
    api_port = models.PositiveIntegerField(default=8729)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='offline')
    last_seen = models.DateTimeField(null=True, blank=True)
    version = models.CharField(max_length=50, blank=True)
    model = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)
    uptime_seconds = models.BigIntegerField(default=0)
    cpu_load = models.IntegerField(default=0)
    memory_usage = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.ip_address})"

    @property
    def is_online(self):
        return self.status == 'online'

    class Meta:
        db_table = 'networking_routers'


class IPPool(models.Model):
    """IP address pools for DHCP"""
    name = models.CharField(max_length=100, unique=True)
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='ip_pools')
    network = models.GenericIPAddressField()
    netmask = models.GenericIPAddressField()
    start_ip = models.GenericIPAddressField()
    end_ip = models.GenericIPAddressField()
    gateway = models.GenericIPAddressField()
    dns_servers = models.TextField(
        blank=True,
        help_text="Comma-separated DNS servers"
    )
    lease_time = models.CharField(
        max_length=20,
        default='1d',
        help_text="Lease time (e.g., 1h, 1d, 1w)"
    )
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.network}/{self.netmask}"

    @property
    def cidr(self):
        """Return CIDR notation"""
        return f"{self.network}/{self.netmask}"

    class Meta:
        db_table = 'networking_ip_pools'


class HotspotProfile(models.Model):
    """Hotspot user profiles"""
    name = models.CharField(max_length=100, unique=True)
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='hotspot_profiles')
    login_page = models.TextField(
        blank=True,
        help_text="Custom login page HTML"
    )
    status_page = models.TextField(
        blank=True,
        help_text="Custom status page HTML"
    )
    advertise_page = models.TextField(
        blank=True,
        help_text="Custom advertisement page HTML"
    )
    dns_name = models.CharField(max_length=100, blank=True)
    html_directory = models.CharField(max_length=200, blank=True)
    http_proxy = models.GenericIPAddressField(blank=True, null=True)
    http_proxy_port = models.PositiveIntegerField(null=True, blank=True)
    smtp_server = models.GenericIPAddressField(blank=True, null=True)
    rate_limit = models.CharField(
        max_length=50,
        blank=True,
        help_text="Rate limit (e.g., 256k/512k)"
    )
    session_timeout = models.CharField(
        max_length=20,
        default='none',
        help_text="Session timeout (e.g., 1h, 1d, none)"
    )
    idle_timeout = models.CharField(
        max_length=20,
        default='5m',
        help_text="Idle timeout (e.g., 5m, 1h)"
    )
    keepalive_timeout = models.CharField(
        max_length=20,
        default='2m',
        help_text="Keepalive timeout"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.router.name}"

    class Meta:
        db_table = 'networking_hotspot_profiles'


class BandwidthProfile(models.Model):
    """Bandwidth control profiles"""
    name = models.CharField(max_length=100, unique=True)
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='bandwidth_profiles')
    upload_limit = models.CharField(
        max_length=20,
        help_text="Upload limit (e.g., 1M, 512k)"
    )
    download_limit = models.CharField(
        max_length=20,
        help_text="Download limit (e.g., 5M, 2M)"
    )
    burst_limit = models.CharField(
        max_length=20,
        blank=True,
        help_text="Burst limit (e.g., 10M)"
    )
    burst_threshold = models.CharField(
        max_length=20,
        blank=True,
        help_text="Burst threshold"
    )
    burst_time = models.CharField(
        max_length=10,
        blank=True,
        help_text="Burst time (e.g., 30s)"
    )
    priority = models.IntegerField(
        default=8,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.download_limit}/{self.upload_limit}"

    class Meta:
        db_table = 'networking_bandwidth_profiles'


class FUPPolicy(models.Model):
    """Fair Usage Policy"""
    name = models.CharField(max_length=100, unique=True)
    data_limit_mb = models.PositiveIntegerField(
        help_text="Data limit in MB"
    )
    reset_period = models.CharField(
        max_length=20,
        help_text="Reset period (e.g., daily, weekly, monthly)"
    )
    throttle_speed = models.CharField(
        max_length=20,
        help_text="Throttle speed after limit (e.g., 256k)"
    )
    block_after_limit = models.BooleanField(
        default=False,
        help_text="Block user after reaching limit"
    )
    notification_threshold = models.IntegerField(
        default=80,
        help_text="Send notification at % of limit"
    )
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.data_limit_mb}MB"

    class Meta:
        db_table = 'networking_fup_policies'


class RADIUSConfig(models.Model):
    """RADIUS server configuration"""
    name = models.CharField(max_length=100, unique=True)
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='radius_configs')
    radius_server = models.GenericIPAddressField()
    auth_port = models.PositiveIntegerField(default=1812)
    acct_port = models.PositiveIntegerField(default=1813)
    shared_secret = models.CharField(max_length=100)
    timeout = models.PositiveIntegerField(default=3)
    retries = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.radius_server}"

    class Meta:
        db_table = 'networking_radius_configs'


class RoamingGroup(models.Model):
    """Roaming groups for multi-site access"""
    name = models.CharField(max_length=100, unique=True)
    routers = models.ManyToManyField(Router, related_name='roaming_groups')
    allow_inter_site = models.BooleanField(
        default=True,
        help_text="Allow roaming between different sites"
    )
    max_concurrent_sessions = models.IntegerField(
        default=1,
        help_text="Maximum concurrent sessions per user"
    )
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'networking_roaming_groups'


class HotspotSession(models.Model):
    """Active hotspot user sessions"""
    STATUS_CHOICES = [
        ('authenticating', 'Authenticating'),
        ('authenticated', 'Authenticated'),
        ('idle', 'Idle'),
        ('active', 'Active'),
        ('terminated', 'Terminated'),
    ]
    
    session_id = models.CharField(
        max_length=100,
        unique=True,
        editable=False
    )
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='hotspot_sessions')
    username = models.CharField(max_length=100)
    user_ip = models.GenericIPAddressField()
    user_mac = models.CharField(max_length=17)
    login_time = models.DateTimeField()
    idle_time = models.DateTimeField(null=True, blank=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    session_time = models.DurationField(null=True, blank=True)
    bytes_in = models.BigIntegerField(default=0)
    bytes_out = models.BigIntegerField(default=0)
    packets_in = models.BigIntegerField(default=0)
    packets_out = models.BigIntegerField(default=0)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='authenticating')
    limit_bytes_in = models.BigIntegerField(null=True, blank=True)
    limit_bytes_out = models.BigIntegerField(null=True, blank=True)
    limit_uptime = models.DurationField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} - {self.user_ip}"

    @property
    def is_active(self):
        return self.status in ['authenticated', 'idle', 'active']

    @property
    def total_bytes(self):
        return self.bytes_in + self.bytes_out

    @property
    def total_packets(self):
        return self.packets_in + self.packets_out

    def save(self, *args, **kwargs):
        if not self.session_id:
            self.session_id = f"HS{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'networking_hotspot_sessions'
        ordering = ['-login_time']


class NetworkLog(models.Model):
    """Network operation logs"""
    LOG_LEVELS = [
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('critical', 'Critical'),
    ]
    
    OPERATION_TYPES = [
        ('auth', 'Authentication'),
        ('dhcp', 'DHCP'),
        ('firewall', 'Firewall'),
        ('queue', 'Bandwidth Queue'),
        ('session', 'Session Management'),
        ('system', 'System'),
        ('other', 'Other'),
    ]
    
    router = models.ForeignKey(Router, on_delete=models.CASCADE, related_name='network_logs')
    level = models.CharField(max_length=10, choices=LOG_LEVELS)
    operation_type = models.CharField(max_length=15, choices=OPERATION_TYPES)
    message = models.TextField()
    details = models.JSONField(default=dict, blank=True)
    user_ip = models.GenericIPAddressField(null=True, blank=True)
    user_mac = models.CharField(max_length=17, blank=True)
    username = models.CharField(max_length=100, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.router.name} - {self.level.upper()} - {self.operation_type}"

    class Meta:
        db_table = 'networking_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['router', 'timestamp']),
            models.Index(fields=['level', 'timestamp']),
            models.Index(fields=['operation_type', 'timestamp']),
        ]
