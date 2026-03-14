"""Celery tasks for management module"""

from celery import shared_task
from django.utils import timezone
from django.db.models import Sum, Count, Avg
from datetime import timedelta
import logging
import os

from .models import Backup, SystemSettings, Report, Analytics, MaintenanceMode

logger = logging.getLogger(__name__)


@shared_task
def generate_daily_reports():
    """Generate daily system reports"""
    from django.conf import settings
    
    today = timezone.now().date()
    generated_count = 0
    
    # Generate revenue report
    from billing.models import Transaction
    from payments.models import Expense
    
    daily_revenue = Transaction.objects.filter(
        created_at__date=today,
        status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    daily_expenses = Expense.objects.filter(
        expense_date=today
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Create daily report
    report = Report.objects.create(
        report_type='daily',
        title=f'Daily Report - {today.strftime("%d %b %Y")}',
        description='Automated daily system report',
        format='json',
        start_date=today,
        end_date=today,
        generated_by=None  # System generated
    )
    
    # Calculate metrics
    report.calculate_metrics()
    report.status = 'completed'
    report.completed_at = timezone.now()
    report.save()
    
    generated_count += 1
    
    logger.info(f"Generated daily report for {today}")
    return f"Generated {generated_count} daily reports"


@shared_task
def backup_database():
    """Create automated database backup"""
    from django.conf import settings
    
    try:
        import subprocess
        import psycopg2
        from datetime import datetime
        
        # Create backup filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"db_backup_{timestamp}.sql"
        
        # Create backup directory
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Get database settings
        db_settings = settings.DATABASES['default']
        
        # Create backup using pg_dump
        cmd = [
            'pg_dump',
            db_settings['NAME'],
            '-h', db_settings['HOST'],
            '-U', db_settings['USER'],
            '-f', os.path.join(backup_dir, filename),
            '--no-password',
            '--verbose',
            '--clean',
            '--if-exists'
        ]
        
        # Set password in environment
        env = os.environ.copy()
        env['PGPASSWORD'] = db_settings['PASSWORD']
        
        # Execute backup
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            # Create backup record
            backup = Backup.objects.create(
                backup_type='full',
                status='completed',
                file_path=os.path.join(backup_dir, filename),
                compression=False,
                description='Automated daily database backup',
                started_at=timezone.now(),
                completed_at=timezone.now()
            )
            
            # Get file size
            if os.path.exists(backup.file_path):
                backup.file_size = os.path.getsize(backup.file_path)
                backup.save()
            
            logger.info(f"Database backup completed: {filename}")
            return f"Backup completed: {filename}"
        else:
            logger.error(f"Database backup failed: {result.stderr}")
            return f"Backup failed: {result.stderr}"
            
    except Exception as e:
        logger.error(f"Database backup error: {str(e)}")
        return f"Backup error: {str(e)}"


@shared_task
def cleanup_old_backups():
    """Clean up old backup files"""
    from django.conf import settings
    import os
    
    backup_dir = os.path.join(settings.BASE_DIR, 'backups')
    
    if not os.path.exists(backup_dir):
        return "Backup directory does not exist"
    
    # Delete backups older than 30 days
    cutoff_date = timezone.now() - timedelta(days=30)
    deleted_count = 0
    
    # Clean up database records
    old_backups = Backup.objects.filter(
        created_at__lt=cutoff_date
    )
    
    for backup in old_backups:
        # Delete file if exists
        if backup.file_path and os.path.exists(backup.file_path):
            try:
                os.remove(backup.file_path)
                deleted_count += 1
            except Exception as e:
                logger.error(f"Failed to delete backup file {backup.file_path}: {str(e)}")
    
    # Delete database records
    deleted_records = old_backups.delete()[0]
    
    logger.info(f"Cleaned up {deleted_count} old backup files and {deleted_records} records")
    return f"Cleaned up {deleted_count} files and {deleted_records} records"


@shared_task
def update_system_analytics():
    """Update system analytics data"""
    from billing.models import User, Transaction, Subscription
    from networking.models import Router, HotspotSession
    
    today = timezone.now().date()
    
    analytics_data = {}
    
    # User analytics
    analytics_data['total_users'] = User.objects.count()
    analytics_data['active_users'] = User.objects.filter(is_active=True).count()
    analytics_data['new_users_today'] = User.objects.filter(date_joined__date=today).count()
    
    # Revenue analytics
    analytics_data['today_revenue'] = Transaction.objects.filter(
        created_at__date=today,
        status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    analytics_data['month_revenue'] = Transaction.objects.filter(
        created_at__date__gte=today.replace(day=1),
        status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Subscription analytics
    analytics_data['active_subscriptions'] = Subscription.objects.filter(
        status='active',
        expires_at__gt=timezone.now()
    ).count()
    
    analytics_data['new_subscriptions_today'] = Subscription.objects.filter(
        created_at__date=today
    ).count()
    
    # Network analytics
    analytics_data['online_routers'] = Router.objects.filter(status='online').count()
    analytics_data['total_routers'] = Router.objects.count()
    analytics_data['active_sessions'] = HotspotSession.objects.filter(
        status__in=['authenticated', 'idle', 'active']
    ).count()
    
    # Store analytics
    for key, value in analytics_data.items():
        Analytics.objects.update_or_create(
            metric_type='system',
            metric_name=key,
            date=today,
            defaults={'value': value}
        )
    
    logger.info(f"Updated system analytics with {len(analytics_data)} metrics")
    return f"Updated {len(analytics_data)} analytics metrics"


@shared_task
def check_system_health():
    """Perform system health checks"""
    health_status = {
        'database': 'healthy',
        'redis': 'healthy',
        'disk_space': 'healthy',
        'memory': 'healthy'
    }
    
    issues = []
    
    # Check database connectivity
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception as e:
        health_status['database'] = 'unhealthy'
        issues.append(f"Database connection failed: {str(e)}")
    
    # Check Redis connectivity
    try:
        import redis
        from django.conf import settings
        
        redis_client = redis.Redis.from_url(settings.CELERY_BROKER_URL)
        redis_client.ping()
    except Exception as e:
        health_status['redis'] = 'unhealthy'
        issues.append(f"Redis connection failed: {str(e)}")
    
    # Check disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage("/")
        free_percent = (free / total) * 100
        
        if free_percent < 10:
            health_status['disk_space'] = 'critical'
            issues.append(f"Low disk space: {free_percent:.1f}% free")
        elif free_percent < 20:
            health_status['disk_space'] = 'warning'
            issues.append(f"Disk space warning: {free_percent:.1f}% free")
    except Exception as e:
        health_status['disk_space'] = 'unknown'
        issues.append(f"Could not check disk space: {str(e)}")
    
    # Check memory usage
    try:
        import psutil
        memory = psutil.virtual_memory()
        if memory.percent > 90:
            health_status['memory'] = 'critical'
            issues.append(f"High memory usage: {memory.percent:.1f}%")
        elif memory.percent > 80:
            health_status['memory'] = 'warning'
            issues.append(f"Memory usage warning: {memory.percent:.1f}%")
    except Exception as e:
        health_status['memory'] = 'unknown'
        issues.append(f"Could not check memory usage: {str(e)}")
    
    # Log health status
    overall_status = 'healthy' if all(status == 'healthy' for status in health_status.values()) else 'unhealthy'
    
    if issues:
        logger.warning(f"System health check failed: {'; '.join(issues)}")
    else:
        logger.info("System health check passed")
    
    return {
        'overall_status': overall_status,
        'components': health_status,
        'issues': issues
    }


@shared_task
def optimize_database():
    """Perform database optimization tasks"""
    from django.db import connection
    
    try:
        with connection.cursor() as cursor:
            # Update table statistics
            cursor.execute("ANALYZE;")
            
            # Vacuum analyze (PostgreSQL)
            cursor.execute("VACUUM ANALYZE;")
            
            # Reindex if needed
            cursor.execute("REINDEX DATABASE CONCURRENTLY;")
        
        logger.info("Database optimization completed")
        return "Database optimization completed"
        
    except Exception as e:
        logger.error(f"Database optimization failed: {str(e)}")
        return f"Database optimization failed: {str(e)}"


@shared_task
def send_system_notifications():
    """Send system notifications to administrators"""
    from .models import Notification, SystemSettings
    
    # Check for critical issues
    critical_issues = []
    
    # Check maintenance mode
    maintenance = MaintenanceMode.objects.filter(is_enabled=True).first()
    if maintenance and maintenance.is_active:
        critical_issues.append("System is in maintenance mode")
    
    # Check router status
    from networking.models import Router
    offline_routers = Router.objects.filter(status='offline').count()
    if offline_routers > 0:
        critical_issues.append(f"{offline_routers} routers are offline")
    
    # Check failed payments
    from billing.models import Transaction
    failed_payments = Transaction.objects.filter(
        status='failed',
        created_at__gte=timezone.now() - timedelta(hours=1)
    ).count()
    
    if failed_payments > 5:
        critical_issues.append(f"High number of failed payments: {failed_payments}")
    
    # Send notifications to admin users
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    admin_users = User.objects.filter(is_staff=True, is_active=True)
    
    for issue in critical_issues:
        for admin in admin_users:
            Notification.objects.create(
                user=admin,
                title='System Alert',
                message=issue,
                notification_type='warning',
                priority='high'
            )
    
    logger.info(f"Sent {len(critical_issues)} system notifications to {admin_users.count()} admins")
    return f"Sent {len(critical_issues)} notifications"


@shared_task
def cleanup_temporary_files():
    """Clean up temporary files and logs"""
    from django.conf import settings
    import os
    import glob
    
    cleaned_count = 0
    
    # Clean up old log files
    log_dir = os.path.join(settings.BASE_DIR, 'logs')
    if os.path.exists(log_dir):
        # Delete log files older than 7 days
        cutoff_time = timezone.now() - timedelta(days=7)
        
        for log_file in glob.glob(os.path.join(log_dir, '*.log*')):
            try:
                file_time = timezone.make_aware(
                    datetime.fromtimestamp(os.path.getmtime(log_file))
                )
                
                if file_time < cutoff_time:
                    os.remove(log_file)
                    cleaned_count += 1
            except Exception as e:
                logger.error(f"Failed to delete log file {log_file}: {str(e)}")
    
    # Clean up temporary files
    temp_dir = os.path.join(settings.BASE_DIR, 'temp')
    if os.path.exists(temp_dir):
        for temp_file in glob.glob(os.path.join(temp_dir, '*')):
            try:
                os.remove(temp_file)
                cleaned_count += 1
            except Exception as e:
                logger.error(f"Failed to delete temp file {temp_file}: {str(e)}")
    
    logger.info(f"Cleaned up {cleaned_count} temporary files")
    return f"Cleaned up {cleaned_count} temporary files"
