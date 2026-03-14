"""Celery tasks for networking module"""

from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

from .models import Router, HotspotSession, NetworkLog
from .services import MikroTikAPI

logger = logging.getLogger(__name__)


@shared_task
def cleanup_old_sessions():
    """Clean up old hotspot sessions"""
    now = timezone.now()
    
    # Find sessions inactive for more than 1 hour
    cutoff_time = now - timedelta(hours=1)
    
    old_sessions = HotspotSession.objects.filter(
        status__in=['authenticated', 'idle', 'active'],
        last_activity__lt=cutoff_time
    )
    
    cleaned_count = 0
    
    for session in old_sessions:
        try:
            # Try to disconnect from router
            router = session.router
            if router.status == 'online':
                api = MikroTikAPI(router)
                api.disconnect_user(session)
            
            # Update session status
            session.status = 'terminated'
            session.logout_time = now
            if session.login_time:
                session.session_time = now - session.login_time
            session.save()
            
            cleaned_count += 1
            logger.info(f"Cleaned up old session {session.session_id}")
            
        except Exception as e:
            logger.error(f"Failed to cleanup session {session.session_id}: {str(e)}")
    
    logger.info(f"Cleaned up {cleaned_count} old sessions")
    return f"Cleaned up {cleaned_count} old sessions"


@shared_task
def sync_router_status():
    """Sync status of all routers"""
    routers = Router.objects.all()
    updated_count = 0
    
    for router in routers:
        try:
            api = MikroTikAPI(router)
            
            if api.test_connection():
                # Router is online, get info
                info = api.get_router_info()
                router.status = 'online'
                router.last_seen = timezone.now()
                router.version = info.get('version', '')
                router.model = info.get('board_name', '')
                router.serial_number = info.get('serial_number', '')
                router.uptime_seconds = info.get('uptime', 0)
                router.cpu_load = info.get('cpu_load', 0)
                router.memory_usage = info.get('memory_usage', 0)
                updated_count += 1
                
                # Log if router just came online
                if router.last_seen and (timezone.now() - router.last_seen).total_seconds() > 300:
                    NetworkLog.objects.create(
                        router=router,
                        level='info',
                        operation_type='system',
                        message=f"Router {router.name} is back online"
                    )
            else:
                # Router is offline
                if router.status == 'online':
                    router.status = 'offline'
                    NetworkLog.objects.create(
                        router=router,
                        level='warning',
                        operation_type='system',
                        message=f"Router {router.name} went offline"
                    )
            
            router.save()
            
        except Exception as e:
            logger.error(f"Failed to sync router {router.name}: {str(e)}")
            
            # Mark router as error if we can't connect
            if router.status != 'error':
                router.status = 'error'
                router.save()
                
                NetworkLog.objects.create(
                    router=router,
                    level='error',
                    operation_type='system',
                    message=f"Failed to connect to router {router.name}: {str(e)}"
                )
    
    logger.info(f"Synced status for {updated_count}/{routers.count()} routers")
    return f"Synced {updated_count}/{routers.count()} routers"


@shared_task
def monitor_bandwidth_usage():
    """Monitor bandwidth usage and apply FUP policies"""
    from billing.models import Subscription
    from .models import FUPPolicy
    
    now = timezone.now()
    monitored_count = 0
    
    # Get active subscriptions with FUP policies
    active_subscriptions = Subscription.objects.filter(
        status='active',
        expires_at__gt=now
    ).select_related('user', 'plan')
    
    for subscription in active_subscriptions:
        try:
            # Check if user has active session
            active_sessions = HotspotSession.objects.filter(
                username=subscription.user.username,
                status__in=['authenticated', 'idle', 'active']
            )
            
            if not active_sessions:
                continue
            
            # Get FUP policy for plan (if any)
            fup_policy = FUPPolicy.objects.filter(is_active=True).first()
            
            if not fup_policy:
                continue
            
            # Check data usage
            usage_percentage = (subscription.data_used_mb / fup_policy.data_limit_mb) * 100
            
            if usage_percentage >= 100:
                # User has exceeded limit, apply throttling
                for session in active_sessions:
                    router = session.router
                    if router.status == 'online':
                        api = MikroTikAPI(router)
                        
                        # Apply throttling bandwidth profile
                        from .models import BandwidthProfile
                        throttle_profile = BandwidthProfile.objects.filter(
                            router=router,
                            download_limit__contains=fup_policy.throttle_speed
                        ).first()
                        
                        if throttle_profile:
                            api.set_bandwidth_limit(session, throttle_profile)
                            monitored_count += 1
                            
                            NetworkLog.objects.create(
                                router=router,
                                level='info',
                                operation_type='queue',
                                message=f"Applied FUP throttling to user {subscription.user.username}",
                                user_ip=session.user_ip,
                                username=session.username
                            )
            
        except Exception as e:
            logger.error(f"Failed to monitor bandwidth for user {subscription.user.username}: {str(e)}")
    
    logger.info(f"Monitored bandwidth for {monitored_count} users")
    return f"Monitored bandwidth for {monitored_count} users"


@shared_task
def backup_router_configs():
    """Backup configurations of all online routers"""
    routers = Router.objects.filter(status='online')
    backup_count = 0
    
    for router in routers:
        try:
            api = MikroTikAPI(router)
            
            # Export configuration
            config = api._execute_command('/system/script/print')
            
            # Save configuration to file
            import os
            backup_dir = os.path.join('backups', 'router_configs')
            os.makedirs(backup_dir, exist_ok=True)
            
            filename = f"router_{router.name}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.rsc"
            filepath = os.path.join(backup_dir, filename)
            
            with open(filepath, 'w') as f:
                for item in config:
                    f.write(f"# {item}\n")
            
            backup_count += 1
            logger.info(f"Backed up configuration for router {router.name}")
            
        except Exception as e:
            logger.error(f"Failed to backup router {router.name}: {str(e)}")
    
    logger.info(f"Backed up {backup_count} router configurations")
    return f"Backed up {backup_count} router configurations"


@shared_task
def optimize_router_performance():
    """Optimize router performance settings"""
    routers = Router.objects.filter(status='online')
    optimized_count = 0
    
    for router in routers:
        try:
            api = MikroTikAPI(router)
            
            # Check CPU and memory usage
            if router.cpu_load > 80 or router.memory_usage > 80:
                # High resource usage, take action
                
                # 1. Clear old DHCP leases
                leases = api.get_dhcp_leases()
                old_leases = [lease for lease in leases if 
                           lease.get('expires-after', '0s') == '0s']
                
                for lease in old_leases:
                    try:
                        lease_id = lease.get('.id')
                        if lease_id:
                            api._execute_command('/ip/dhcp-server/lease/remove', 
                                                **{'.id': lease_id})
                    except:
                        pass
                
                # 2. Clear connection tracking table
                api._execute_command('/ip/firewall/connection/reset')
                
                optimized_count += 1
                logger.info(f"Optimized performance for router {router.name}")
                
                NetworkLog.objects.create(
                    router=router,
                    level='info',
                    operation_type='system',
                    message=f"Router optimization performed due to high resource usage"
                )
            
        except Exception as e:
            logger.error(f"Failed to optimize router {router.name}: {str(e)}")
    
    logger.info(f"Optimized {optimized_count} routers")
    return f"Optimized {optimized_count} routers"


@shared_task
def generate_network_statistics():
    """Generate network performance statistics"""
    from management.models import Analytics
    
    now = timezone.now().date()
    
    # Calculate network statistics
    total_routers = Router.objects.count()
    online_routers = Router.objects.filter(status='online').count()
    active_sessions = HotspotSession.objects.filter(
        status__in=['authenticated', 'idle', 'active']
    ).count()
    
    # Calculate total data transferred
    total_data = HotspotSession.objects.aggregate(
        total_bytes=models.Sum('bytes_in') + models.Sum('bytes_out')
    )['total_bytes'] or 0
    
    # Store in analytics
    Analytics.objects.update_or_create(
        metric_type='network',
        metric_name='total_routers',
        date=now,
        defaults={'value': total_routers}
    )
    
    Analytics.objects.update_or_create(
        metric_type='network',
        metric_name='online_routers',
        date=now,
        defaults={'value': online_routers}
    )
    
    Analytics.objects.update_or_create(
        metric_type='network',
        metric_name='active_sessions',
        date=now,
        defaults={'value': active_sessions}
    )
    
    Analytics.objects.update_or_create(
        metric_type='network',
        metric_name='total_data_transferred',
        date=now,
        defaults={'value': total_data, 'unit': 'bytes'}
    )
    
    logger.info(f"Generated network statistics: {online_routers}/{total_routers} routers online, {active_sessions} active sessions")
    return f"Network stats: {online_routers}/{total_routers} routers online, {active_sessions} active sessions"
