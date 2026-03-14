from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Sum, Count, Q
from decimal import Decimal
import uuid

User = get_user_model()


class Analytics(models.Model):
    """System analytics and metrics"""
    METRIC_TYPES = [
        ('revenue', 'Revenue'),
        ('users', 'Users'),
        ('sessions', 'Sessions'),
        ('data', 'Data Usage'),
        ('performance', 'Performance'),
        ('marketing', 'Marketing'),
        ('support', 'Support'),
    ]
    
    metric_type = models.CharField(max_length=15, choices=METRIC_TYPES)
    metric_name = models.CharField(max_length=100)
    value = models.DecimalField(max_digits=15, decimal_places=2)
    unit = models.CharField(max_length=20, blank=True)
    date = models.DateField()
    additional_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.metric_name} - {self.value} {self.unit} ({self.date})"

    class Meta:
        db_table = 'management_analytics'
        unique_together = ['metric_type', 'metric_name', 'date']
        ordering = ['-date', 'metric_type', 'metric_name']


class Report(models.Model):
    """Generated system reports"""
    REPORT_TYPES = [
        ('daily', 'Daily Report'),
        ('weekly', 'Weekly Report'),
        ('monthly', 'Monthly Report'),
        ('quarterly', 'Quarterly Report'),
        ('yearly', 'Yearly Report'),
        ('custom', 'Custom Report'),
    ]
    
    FORMATS = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV'),
        ('json', 'JSON'),
    ]
    
    STATUS_CHOICES = [
        ('generating', 'Generating'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    report_id = models.CharField(
        max_length=50,
        unique=True,
        editable=False
    )
    report_type = models.CharField(max_length=10, choices=REPORT_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    format = models.CharField(max_length=5, choices=FORMATS, default='pdf')
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='generating')
    start_date = models.DateField()
    end_date = models.DateField()
    file_path = models.CharField(max_length=500, blank=True)
    file_size = models.BigIntegerField(null=True, blank=True)
    parameters = models.JSONField(default=dict, blank=True)
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='management_generated_reports'
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.title} - {self.report_type}"

    def save(self, *args, **kwargs):
        if not self.report_id:
            self.report_id = f"RPT{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'management_reports'
        ordering = ['-generated_at']


class SystemSettings(models.Model):
    """System configuration settings"""
    SETTING_TYPES = [
        ('string', 'String'),
        ('integer', 'Integer'),
        ('decimal', 'Decimal'),
        ('boolean', 'Boolean'),
        ('json', 'JSON'),
    ]
    
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    setting_type = models.CharField(max_length=10, choices=SETTING_TYPES, default='string')
    category = models.CharField(max_length=50, default='general')
    description = models.TextField(blank=True)
    is_public = models.BooleanField(
        default=False,
        help_text="Whether this setting can be accessed via API"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.key} = {self.value}"

    def get_typed_value(self):
        """Return value in the correct type"""
        if self.setting_type == 'integer':
            return int(self.value)
        elif self.setting_type == 'decimal':
            return Decimal(self.value)
        elif self.setting_type == 'boolean':
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.setting_type == 'json':
            import json
            return json.loads(self.value)
        return self.value

    class Meta:
        db_table = 'management_settings'
        ordering = ['category', 'key']


class SystemLog(models.Model):
    """System operation logs"""
    LOG_LEVELS = [
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('critical', 'Critical'),
    ]
    
    CATEGORIES = [
        ('auth', 'Authentication'),
        ('payment', 'Payment'),
        ('network', 'Network'),
        ('system', 'System'),
        ('api', 'API'),
        ('user', 'User Management'),
        ('other', 'Other'),
    ]
    
    level = models.CharField(max_length=10, choices=LOG_LEVELS)
    category = models.CharField(max_length=15, choices=CATEGORIES)
    message = models.TextField()
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='system_logs'
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    request_data = models.JSONField(default=dict, blank=True)
    response_data = models.JSONField(default=dict, blank=True)
    duration_ms = models.IntegerField(null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.level.upper()} - {self.category} - {self.message[:50]}"

    class Meta:
        db_table = 'management_system_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['level', 'timestamp']),
            models.Index(fields=['category', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
        ]


class Backup(models.Model):
    """System backup records"""
    BACKUP_TYPES = [
        ('full', 'Full Backup'),
        ('incremental', 'Incremental Backup'),
        ('config', 'Configuration Only'),
        ('database', 'Database Only'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    backup_id = models.CharField(
        max_length=50,
        unique=True,
        editable=False
    )
    backup_type = models.CharField(max_length=12, choices=BACKUP_TYPES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    file_path = models.CharField(max_length=500, blank=True)
    file_size = models.BigIntegerField(null=True, blank=True)
    compression = models.BooleanField(default=True)
    encryption = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_backups'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.backup_type} - {self.status}"

    @property
    def duration(self):
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None

    def save(self, *args, **kwargs):
        if not self.backup_id:
            self.backup_id = f"BKP{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'management_backups'
        ordering = ['-created_at']


class Notification(models.Model):
    """System notifications"""
    NOTIFICATION_TYPES = [
        ('info', 'Information'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('system', 'System'),
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=10, choices=NOTIFICATION_TYPES)
    priority = models.CharField(max_length=10, choices=PRIORITY_LEVELS, default='medium')
    is_read = models.BooleanField(default=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    action_url = models.URLField(blank=True)
    action_text = models.CharField(max_length=50, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    @property
    def is_expired(self):
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False

    def mark_as_read(self):
        self.is_read = True
        self.read_at = timezone.now()
        self.save()

    class Meta:
        db_table = 'management_notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', 'created_at']),
            models.Index(fields=['priority', 'created_at']),
        ]


class DashboardWidget(models.Model):
    """Dashboard widget configurations"""
    WIDGET_TYPES = [
        ('stat', 'Statistics'),
        ('chart', 'Chart'),
        ('table', 'Table'),
        ('list', 'List'),
        ('alert', 'Alert'),
    ]
    
    name = models.CharField(max_length=100)
    widget_type = models.CharField(max_length=10, choices=WIDGET_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    data_source = models.CharField(max_length=200, help_text="API endpoint or data source")
    config_data = models.JSONField(default=dict, blank=True)
    is_enabled = models.BooleanField(default=True)
    position = models.IntegerField(default=0)
    size = models.CharField(
        max_length=20,
        default='medium',
        help_text="Widget size: small, medium, large, full"
    )
    refresh_interval = models.IntegerField(
        default=0,
        help_text="Refresh interval in seconds, 0 for no auto-refresh"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_widgets'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'management_dashboard_widgets'
        ordering = ['position', 'name']


class MaintenanceMode(models.Model):
    """Maintenance mode settings"""
    is_enabled = models.BooleanField(default=False)
    message = models.TextField(
        default="System is under maintenance. Please try again later."
    )
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    allowed_ips = models.TextField(
        blank=True,
        help_text="Comma-separated IP addresses allowed during maintenance"
    )
    bypass_code = models.CharField(
        max_length=50,
        blank=True,
        help_text="Code to bypass maintenance mode"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Maintenance Mode: {'Enabled' if self.is_enabled else 'Disabled'}"

    @property
    def is_active(self):
        if not self.is_enabled:
            return False
        
        now = timezone.now()
        if self.start_time and self.end_time:
            return self.start_time <= now <= self.end_time
        elif self.start_time:
            return now >= self.start_time
        elif self.end_time:
            return now <= self.end_time
        
        return True

    class Meta:
        db_table = 'management_maintenance_mode'
