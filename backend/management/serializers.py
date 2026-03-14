from rest_framework import serializers
from .models import (
    Analytics, Report, SystemSettings, SystemLog, Backup,
    Notification, DashboardWidget, MaintenanceMode
)


class AnalyticsSerializer(serializers.ModelSerializer):
    """Analytics data serializer"""
    formatted_value = serializers.SerializerMethodField()

    class Meta:
        model = Analytics
        fields = [
            'id', 'metric_type', 'metric_name', 'value',
            'formatted_value', 'unit', 'date', 'additional_data',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_formatted_value(self, obj):
        """Format value with unit"""
        if obj.unit:
            return f"{obj.value} {obj.unit}"
        return str(obj.value)


class ReportSerializer(serializers.ModelSerializer):
    """Report serializer"""
    generated_by_name = serializers.ReadOnlyField(source='generated_by.get_full_name')
    report_type_display = serializers.SerializerMethodField()
    format_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    file_size_display = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            'id', 'report_id', 'report_type', 'report_type_display',
            'title', 'description', 'format', 'format_display',
            'status', 'status_display', 'start_date', 'end_date',
            'file_path', 'file_size', 'file_size_display',
            'parameters', 'generated_by', 'generated_by_name',
            'generated_at', 'completed_at'
        ]
        read_only_fields = ['id', 'report_id', 'generated_at', 'completed_at']

    def get_report_type_display(self, obj):
        return dict(Report.REPORT_TYPES).get(obj.report_type, obj.report_type)

    def get_format_display(self, obj):
        return dict(Report.FORMATS).get(obj.format, obj.format.upper())

    def get_status_display(self, obj):
        return dict(Report.STATUS_CHOICES).get(obj.status, obj.status)

    def get_file_size_display(self, obj):
        """Format file size in human readable format"""
        if not obj.file_size:
            return "N/A"
        
        size = obj.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


class SystemSettingsSerializer(serializers.ModelSerializer):
    """System settings serializer"""
    typed_value = serializers.SerializerMethodField()
    setting_type_display = serializers.SerializerMethodField()

    class Meta:
        model = SystemSettings
        fields = [
            'id', 'key', 'value', 'typed_value', 'setting_type',
            'setting_type_display', 'category', 'description',
            'is_public', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_typed_value(self, obj):
        return obj.get_typed_value()

    def get_setting_type_display(self, obj):
        return dict(SystemSettings.SETTING_TYPES).get(obj.setting_type, obj.setting_type)


class SystemLogSerializer(serializers.ModelSerializer):
    """System log serializer"""
    username = serializers.ReadOnlyField(source='user.username')
    level_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    formatted_timestamp = serializers.SerializerMethodField()
    duration_display = serializers.SerializerMethodField()

    class Meta:
        model = SystemLog
        fields = [
            'id', 'level', 'level_display', 'category', 'category_display',
            'message', 'user', 'username', 'ip_address', 'user_agent',
            'request_data', 'response_data', 'duration_ms',
            'duration_display', 'timestamp', 'formatted_timestamp'
        ]
        read_only_fields = ['id', 'timestamp']

    def get_level_display(self, obj):
        return dict(SystemLog.LOG_LEVELS).get(obj.level, obj.level)

    def get_category_display(self, obj):
        return dict(SystemLog.CATEGORIES).get(obj.category, obj.category)

    def get_formatted_timestamp(self, obj):
        return obj.timestamp.strftime('%Y-%m-%d %H:%M:%S')

    def get_duration_display(self, obj):
        if obj.duration_ms:
            if obj.duration_ms < 1000:
                return f"{obj.duration_ms}ms"
            else:
                return f"{obj.duration_ms / 1000:.2f}s"
        return "N/A"


class BackupSerializer(serializers.ModelSerializer):
    """Backup serializer"""
    created_by_name = serializers.ReadOnlyField(source='created_by.get_full_name')
    backup_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    duration_display = serializers.SerializerMethodField()
    file_size_display = serializers.SerializerMethodField()

    class Meta:
        model = Backup
        fields = [
            'id', 'backup_id', 'backup_type', 'backup_type_display',
            'status', 'status_display', 'file_path', 'file_size',
            'file_size_display', 'compression', 'encryption',
            'description', 'error_message', 'started_at',
            'completed_at', 'duration_display', 'created_by',
            'created_by_name', 'created_at'
        ]
        read_only_fields = ['id', 'backup_id', 'created_at']

    def get_backup_type_display(self, obj):
        return dict(Backup.BACKUP_TYPES).get(obj.backup_type, obj.backup_type)

    def get_status_display(self, obj):
        return dict(Backup.STATUS_CHOICES).get(obj.status, obj.status)

    def get_duration_display(self, obj):
        if obj.started_at and obj.completed_at:
            duration = obj.completed_at - obj.started_at
            total_seconds = duration.total_seconds()
            hours = int(total_seconds // 3600)
            minutes = int((total_seconds % 3600) // 60)
            seconds = int(total_seconds % 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return "N/A"

    def get_file_size_display(self, obj):
        """Format file size in human readable format"""
        if not obj.file_size:
            return "N/A"
        
        size = obj.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


class NotificationSerializer(serializers.ModelSerializer):
    """Notification serializer"""
    notification_type_display = serializers.SerializerMethodField()
    priority_display = serializers.SerializerMethodField()
    is_expired = serializers.ReadOnlyField()
    formatted_created_at = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'message', 'notification_type',
            'notification_type_display', 'priority', 'priority_display',
            'is_read', 'is_expired', 'action_url', 'action_text',
            'expires_at', 'created_at', 'formatted_created_at',
            'read_at'
        ]
        read_only_fields = ['id', 'created_at', 'read_at']

    def get_notification_type_display(self, obj):
        return dict(Notification.NOTIFICATION_TYPES).get(obj.notification_type, obj.notification_type)

    def get_priority_display(self, obj):
        return dict(Notification.PRIORITY_LEVELS).get(obj.priority, obj.priority)

    def get_formatted_created_at(self, obj):
        return obj.created_at.strftime('%Y-%m-%d %H:%M:%S')


class DashboardWidgetSerializer(serializers.ModelSerializer):
    """Dashboard widget serializer"""
    widget_type_display = serializers.SerializerMethodField()
    size_display = serializers.SerializerMethodField()

    class Meta:
        model = DashboardWidget
        fields = [
            'id', 'name', 'widget_type', 'widget_type_display',
            'title', 'description', 'icon', 'data_source',
            'config_data', 'is_enabled', 'position', 'size',
            'size_display', 'refresh_interval', 'created_by',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_widget_type_display(self, obj):
        return dict(DashboardWidget.WIDGET_TYPES).get(obj.widget_type, obj.widget_type)

    def get_size_display(self, obj):
        size_mapping = {
            'small': 'Small (1x1)',
            'medium': 'Medium (2x1)',
            'large': 'Large (2x2)',
            'full': 'Full Width'
        }
        return size_mapping.get(obj.size, obj.size.title())


class MaintenanceModeSerializer(serializers.ModelSerializer):
    """Maintenance mode serializer"""
    is_active = serializers.ReadOnlyField()
    duration_display = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceMode
        fields = [
            'id', 'is_enabled', 'is_active', 'message',
            'start_time', 'end_time', 'duration_display',
            'allowed_ips', 'bypass_code', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_duration_display(self, obj):
        if obj.start_time and obj.end_time:
            duration = obj.end_time - obj.start_time
            total_seconds = duration.total_seconds()
            days = int(total_seconds // 86400)
            hours = int((total_seconds % 86400) // 3600)
            minutes = int((total_seconds % 3600) // 60)
            
            parts = []
            if days > 0:
                parts.append(f"{days}d")
            if hours > 0:
                parts.append(f"{hours}h")
            if minutes > 0:
                parts.append(f"{minutes}m")
            
            return " ".join(parts) if parts else "0m"
        return "N/A"


class MetricRecordSerializer(serializers.Serializer):
    """Metric recording serializer"""
    metric_type = serializers.ChoiceField(choices=Analytics.METRIC_TYPES)
    metric_name = serializers.CharField(max_length=100)
    value = serializers.FloatField()
    unit = serializers.CharField(max_length=20, required=False, allow_blank=True)
    date = serializers.DateField(required=False)
    additional_data = serializers.JSONField(required=False, default=dict)


class ReportGenerationSerializer(serializers.Serializer):
    """Report generation serializer"""
    report_type = serializers.ChoiceField(choices=Report.REPORT_TYPES)
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    format = serializers.ChoiceField(choices=Report.FORMATS, default='pdf')
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    parameters = serializers.JSONField(required=False, default=dict)


class BackupCreationSerializer(serializers.Serializer):
    """Backup creation serializer"""
    backup_type = serializers.ChoiceField(choices=Backup.BACKUP_TYPES)
    description = serializers.CharField(required=False, allow_blank=True)
    compression = serializers.BooleanField(default=True)
    encryption = serializers.BooleanField(default=False)


class SystemSettingsBulkSerializer(serializers.Serializer):
    """Bulk system settings update serializer"""
    settings = serializers.DictField(
        child=serializers.DictField(
            child=serializers.CharField()
        )
    )


class NotificationBulkSerializer(serializers.Serializer):
    """Bulk notification operations serializer"""
    notification_ids = serializers.ListField(
        child=serializers.IntegerField()
    )
    action = serializers.ChoiceField(choices=['mark_read', 'mark_unread', 'delete'])


class LogExportSerializer(serializers.Serializer):
    """Log export serializer"""
    format = serializers.ChoiceField(choices=['csv', 'json'], default='csv')
    limit = serializers.IntegerField(default=1000, min_value=1, max_value=10000)
    level = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)


class MaintenanceModeSerializer(serializers.Serializer):
    """Maintenance mode control serializer"""
    is_enabled = serializers.BooleanField()
    message = serializers.CharField(required=False, allow_blank=True)
    start_time = serializers.DateTimeField(required=False, allow_null=True)
    end_time = serializers.DateTimeField(required=False, allow_null=True)
    allowed_ips = serializers.CharField(required=False, allow_blank=True)
    bypass_code = serializers.CharField(required=False, allow_blank=True)
