from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.utils import timezone
from django.db.models import Q, Sum, Count, Avg
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
import uuid
import json

from .models import (
    Analytics, Report, SystemSettings, SystemLog, Backup,
    Notification, DashboardWidget, MaintenanceMode
)
from .serializers import (
    AnalyticsSerializer, ReportSerializer, SystemSettingsSerializer,
    SystemLogSerializer, BackupSerializer, NotificationSerializer,
    DashboardWidgetSerializer, MaintenanceModeSerializer
)


class AnalyticsViewSet(viewsets.ModelViewSet):
    """Analytics data management API endpoints"""
    queryset = Analytics.objects.all()
    serializer_class = AnalyticsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Analytics.objects.all()
        metric_type = self.request.query_params.get('metric_type', None)
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if metric_type:
            queryset = queryset.filter(metric_type=metric_type)
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
            
        return queryset.order_by('-date', 'metric_type', 'metric_name')

    @action(detail=False, methods=['post'])
    def record_metric(self, request):
        """Record analytics metric"""
        data = request.data
        
        metric = Analytics.objects.create(
            metric_type=data.get('metric_type'),
            metric_name=data.get('metric_name'),
            value=data.get('value'),
            unit=data.get('unit', ''),
            date=data.get('date', timezone.now().date()),
            additional_data=data.get('additional_data', {})
        )
        
        serializer = AnalyticsSerializer(metric)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def dashboard_metrics(self, request):
        """Get dashboard analytics metrics"""
        today = timezone.now().date()
        this_month = today.replace(day=1)
        last_month = (this_month - timedelta(days=1)).replace(day=1)
        
        metrics = {}
        
        # Revenue metrics
        from billing.models import Transaction
        today_revenue = Transaction.objects.filter(
            created_at__date=today,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        month_revenue = Transaction.objects.filter(
            created_at__date__gte=this_month,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        metrics['revenue'] = {
            'today': float(today_revenue),
            'month': float(month_revenue),
            'growth': self._calculate_growth(month_revenue, last_month)
        }
        
        # User metrics
        from billing.models import User
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        new_users_month = User.objects.filter(
            date_joined__date__gte=this_month
        ).count()
        
        metrics['users'] = {
            'total': total_users,
            'active': active_users,
            'new_this_month': new_users_month
        }
        
        # Session metrics
        from networking.models import HotspotSession
        active_sessions = HotspotSession.objects.filter(
            status__in=['authenticated', 'idle', 'active']
        ).count()
        
        today_sessions = HotspotSession.objects.filter(
            login_time__date=today
        ).count()
        
        metrics['sessions'] = {
            'active': active_sessions,
            'today': today_sessions
        }
        
        return Response(metrics)

    def _calculate_growth(self, current, previous_period):
        """Calculate growth percentage"""
        if previous_period == 0:
            return 100.0
        return ((current - previous_period) / previous_period) * 100


class ReportViewSet(viewsets.ModelViewSet):
    """Report management API endpoints"""
    queryset = Report.objects.all()
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Report.objects.select_related('generated_by').all()
        report_type = self.request.query_params.get('report_type', None)
        status_param = self.request.query_params.get('status', None)
        
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-generated_at')

    @action(detail=True, methods=['post'])
    def generate(self, request, pk=None):
        """Generate report file"""
        report = self.get_object()
        
        try:
            # Update status
            report.status = 'generating'
            report.save()
            
            # Generate report based on type
            if report.report_type == 'daily':
                self._generate_daily_report(report)
            elif report.report_type == 'weekly':
                self._generate_weekly_report(report)
            elif report.report_type == 'monthly':
                self._generate_monthly_report(report)
            else:
                self._generate_custom_report(report)
            
            report.status = 'completed'
            report.completed_at = timezone.now()
            report.save()
            
            return Response({'status': 'report generated'})
        except Exception as e:
            report.status = 'failed'
            report.save()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _generate_daily_report(self, report):
        """Generate daily report"""
        # Implementation for daily report generation
        pass

    def _generate_weekly_report(self, report):
        """Generate weekly report"""
        # Implementation for weekly report generation
        pass

    def _generate_monthly_report(self, report):
        """Generate monthly report"""
        # Implementation for monthly report generation
        pass

    def _generate_custom_report(self, report):
        """Generate custom report"""
        # Implementation for custom report generation
        pass

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download report file"""
        report = self.get_object()
        
        if report.status != 'completed' or not report.file_path:
            return Response(
                {'error': 'Report not available for download'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Return file for download
        from django.http import FileResponse
        import os
        
        if os.path.exists(report.file_path):
            return FileResponse(
                open(report.file_path, 'rb'),
                as_attachment=True,
                filename=os.path.basename(report.file_path)
            )
        
        return Response(
            {'error': 'Report file not found'},
            status=status.HTTP_404_NOT_FOUND
        )


class SystemSettingsViewSet(viewsets.ModelViewSet):
    """System settings management API endpoints"""
    queryset = SystemSettings.objects.all()
    serializer_class = SystemSettingsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SystemSettings.objects.all()
        category = self.request.query_params.get('category', None)
        public_only = self.request.query_params.get('public_only', 'false').lower() == 'true'
        
        if category:
            queryset = queryset.filter(category=category)
        if public_only:
            queryset = queryset.filter(is_public=True)
            
        return queryset.order_by('category', 'key')

    @action(detail=False, methods=['get'])
    def public_settings(self, request):
        """Get public system settings"""
        settings = SystemSettings.objects.filter(is_public=True)
        data = {setting.key: setting.get_typed_value() for setting in settings}
        return Response(data)

    @action(detail=True, methods=['post'])
    def update_value(self, request, pk=None):
        """Update setting value"""
        setting = self.get_object()
        new_value = request.data.get('value')
        
        if new_value is not None:
            setting.value = str(new_value)
            setting.save()
            
        serializer = SystemSettingsSerializer(setting)
        return Response(serializer.data)


class SystemLogViewSet(viewsets.ModelViewSet):
    """System log viewing API endpoints"""
    queryset = SystemLog.objects.all()
    serializer_class = SystemLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SystemLog.objects.select_related('user').all()
        level = self.request.query_params.get('level', None)
        category = self.request.query_params.get('category', None)
        user_id = self.request.query_params.get('user_id', None)
        
        if level:
            queryset = queryset.filter(level=level)
        if category:
            queryset = queryset.filter(category=category)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset.order_by('-timestamp')

    @action(detail=False, methods=['get'])
    def export(self, request):
        """Export system logs"""
        format_type = request.query_params.get('format', 'csv')
        limit = int(request.query_params.get('limit', 1000))
        
        logs = self.get_queryset()[:limit]
        
        if format_type == 'csv':
            import csv
            from django.http import HttpResponse
            
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="system_logs.csv"'
            
            writer = csv.writer(response)
            writer.writerow([
                'Timestamp', 'Level', 'Category', 'User', 'IP Address',
                'Message', 'Duration (ms)'
            ])
            
            for log in logs:
                writer.writerow([
                    log.timestamp,
                    log.level,
                    log.category,
                    log.user.username if log.user else 'System',
                    log.ip_address,
                    log.message,
                    log.duration_ms
                ])
            
            return response
        
        return Response({'error': 'Unsupported format'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def clear_logs(self, request):
        """Clear system logs (admin only)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        days = int(request.data.get('days', 30))
        cutoff_date = timezone.now() - timedelta(days=days)
        
        deleted_count = SystemLog.objects.filter(
            timestamp__lt=cutoff_date
        ).delete()[0]
        
        return Response({
            'status': 'logs cleared',
            'deleted_count': deleted_count
        })


class BackupViewSet(viewsets.ModelViewSet):
    """Backup management API endpoints"""
    queryset = Backup.objects.all()
    serializer_class = BackupSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Backup.objects.select_related('created_by').all()
        backup_type = self.request.query_params.get('backup_type', None)
        status_param = self.request.query_params.get('status', None)
        
        if backup_type:
            queryset = queryset.filter(backup_type=backup_type)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def start_backup(self, request, pk=None):
        """Start backup process"""
        backup = self.get_object()
        
        if backup.status != 'pending':
            return Response(
                {'error': 'Backup already started or completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            backup.status = 'running'
            backup.started_at = timezone.now()
            backup.save()
            
            # Start backup process (would be async in production)
            self._perform_backup(backup)
            
            return Response({'status': 'backup started'})
        except Exception as e:
            backup.status = 'failed'
            backup.error_message = str(e)
            backup.save()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _perform_backup(self, backup):
        """Perform backup operation"""
        import subprocess
        import os
        
        try:
            # Create backup filename
            filename = f"backup_{backup.backup_type}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.sql"
            backup_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(backup_dir, exist_ok=True)
            backup.file_path = os.path.join(backup_dir, filename)
            
            # Perform database backup
            cmd = [
                'pg_dump',
                settings.DATABASES['default']['NAME'],
                '-h', settings.DATABASES['default']['HOST'],
                '-U', settings.DATABASES['default']['USER'],
                '-f', backup.file_path
            ]
            
            subprocess.run(cmd, check=True)
            
            # Update backup status
            backup.status = 'completed'
            backup.completed_at = timezone.now()
            
            # Get file size
            if os.path.exists(backup.file_path):
                backup.file_size = os.path.getsize(backup.file_path)
            
            backup.save()
            
        except Exception as e:
            backup.status = 'failed'
            backup.error_message = str(e)
            backup.save()
            raise


class NotificationViewSet(viewsets.ModelViewSet):
    """Notification management API endpoints"""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Notification.objects.filter(user=self.request.user)
        is_read = self.request.query_params.get('is_read', None)
        
        if is_read is not None:
            queryset = queryset.filter(is_read=is_read.lower() == 'true')
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.mark_as_read()
        return Response({'status': 'marked as read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        self.get_queryset().update(is_read=True, read_at=timezone.now())
        return Response({'status': 'all notifications marked as read'})

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get unread notifications count"""
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'unread_count': count})


class DashboardWidgetViewSet(viewsets.ModelViewSet):
    """Dashboard widget management API endpoints"""
    queryset = DashboardWidget.objects.all()
    serializer_class = DashboardWidgetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = DashboardWidget.objects.filter(is_enabled=True)
        return queryset.order_by('position', 'name')

    @action(detail=False, methods=['get'])
    def user_widgets(self, request):
        """Get widgets for user dashboard"""
        widgets = self.get_queryset()
        serializer = DashboardWidgetSerializer(widgets, many=True)
        return Response(serializer.data)


class MaintenanceModeViewSet(viewsets.ModelViewSet):
    """Maintenance mode management API endpoints"""
    queryset = MaintenanceMode.objects.all()
    serializer_class = MaintenanceModeSerializer
    permission_classes = [IsAdminUser]

    @action(detail=False, methods=['get'])
    def status(self, request):
        """Get maintenance mode status"""
        maintenance = MaintenanceMode.objects.first()
        if not maintenance:
            maintenance = MaintenanceMode.objects.create()
        
        serializer = MaintenanceModeSerializer(maintenance)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def enable(self, request):
        """Enable maintenance mode"""
        maintenance = MaintenanceMode.objects.first()
        if not maintenance:
            maintenance = MaintenanceMode.objects.create()
        
        maintenance.is_enabled = True
        maintenance.start_time = request.data.get('start_time')
        maintenance.end_time = request.data.get('end_time')
        maintenance.message = request.data.get('message', maintenance.message)
        maintenance.allowed_ips = request.data.get('allowed_ips', maintenance.allowed_ips)
        maintenance.bypass_code = request.data.get('bypass_code', maintenance.bypass_code)
        maintenance.save()
        
        return Response({'status': 'maintenance mode enabled'})

    @action(detail=False, methods=['post'])
    def disable(self, request):
        """Disable maintenance mode"""
        maintenance = MaintenanceMode.objects.first()
        if maintenance:
            maintenance.is_enabled = False
            maintenance.save()
        
        return Response({'status': 'maintenance mode disabled'})


class ManagementDashboardAPIView(generics.GenericAPIView):
    """Management dashboard statistics API endpoint"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get management dashboard statistics"""
        now = timezone.now()
        
        stats = {
            'analytics': {
                'total_metrics': Analytics.objects.count(),
                'today_metrics': Analytics.objects.filter(date=now.date()).count(),
            },
            'reports': {
                'total': Report.objects.count(),
                'completed': Report.objects.filter(status='completed').count(),
                'generating': Report.objects.filter(status='generating').count(),
            },
            'backups': {
                'total': Backup.objects.count(),
                'completed': Backup.objects.filter(status='completed').count(),
                'failed': Backup.objects.filter(status='failed').count(),
            },
            'notifications': {
                'unread': Notification.objects.filter(
                    user=request.user, is_read=False
                ).count(),
                'total': Notification.objects.filter(user=request.user).count(),
            },
            'system_logs': {
                'today': SystemLog.objects.filter(timestamp__date=now.date()).count(),
                'errors': SystemLog.objects.filter(
                    level='error',
                    timestamp__date=now.date()
                ).count(),
            },
            'maintenance': {
                'enabled': MaintenanceMode.objects.filter(is_enabled=True).exists()
            }
        }
        
        return Response(stats)
