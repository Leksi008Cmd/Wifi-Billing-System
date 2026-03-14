"""Celery tasks for billing module"""

from celery import shared_task
from django.utils import timezone
from django.db.models import Sum, Count
from datetime import timedelta
import logging

from .models import Subscription, Transaction, User, SMSLog, LoyaltyPoint
from networking.models import HotspotSession, Router

logger = logging.getLogger(__name__)


@shared_task
def check_expired_subscriptions():
    """Check and update expired subscriptions"""
    now = timezone.now()
    expired_count = 0
    
    # Find expired subscriptions
    expired_subscriptions = Subscription.objects.filter(
        status='active',
        expires_at__lt=now
    )
    
    for subscription in expired_subscriptions:
        subscription.status = 'expired'
        subscription.save()
        expired_count += 1
        
        # Disconnect user from router if still connected
        try:
            from networking.services import MikroTikAPI
            
            # Find active session for this user
            active_sessions = HotspotSession.objects.filter(
                username=subscription.user.username,
                status__in=['authenticated', 'idle', 'active']
            )
            
            for session in active_sessions:
                router = session.router
                if router.status == 'online':
                    api = MikroTikAPI(router)
                    api.disconnect_user(session)
                    
                    session.status = 'terminated'
                    session.logout_time = now
                    if session.login_time:
                        session.session_time = now - session.login_time
                    session.save()
                    
                    logger.info(f"Disconnected user {subscription.user.username} due to expired subscription")
                    
        except Exception as e:
            logger.error(f"Failed to disconnect user {subscription.user.username}: {str(e)}")
    
    logger.info(f"Updated {expired_count} expired subscriptions")
    return f"Updated {expired_count} expired subscriptions"


@shared_task
def send_expiry_notifications():
    """Send notifications for subscriptions expiring soon"""
    now = timezone.now()
    warning_hours = [24, 6, 1]  # Send warnings at 24h, 6h, and 1h before expiry
    
    sent_count = 0
    
    for hours in warning_hours:
        warning_time = now + timedelta(hours=hours)
        
        # Find subscriptions expiring in the specified hours
        expiring_subscriptions = Subscription.objects.filter(
            status='active',
            expires_at__lte=warning_time,
            expires_at__gt=warning_time - timedelta(minutes=30)  # Within 30 minute window
        )
        
        for subscription in expiring_subscriptions:
            # Check if notification already sent for this timeframe
            last_notification = SMSLog.objects.filter(
                recipient_phone=subscription.user.phone,
                message__contains=f"expiring in {hours} hours"
            ).order_by('-created_at').first()
            
            # Skip if notification sent in last 12 hours
            if last_notification and (now - last_notification.created_at).total_seconds() < 43200:
                continue
            
            # Send SMS notification
            message = f"Dear {subscription.user.username}, your WiFi plan ({subscription.plan.name}) is expiring in {hours} hours. Renew early to avoid disconnection. Thank you!"
            
            try:
                # Create SMS log
                sms_log = SMSLog.objects.create(
                    recipient_phone=subscription.user.phone,
                    message=message,
                    status='sent',
                    sent_at=now
                )
                
                # In production, integrate with actual SMS service
                # For now, just mark as sent
                
                sent_count += 1
                logger.info(f"Sent expiry notification to {subscription.user.phone}")
                
            except Exception as e:
                logger.error(f"Failed to send SMS to {subscription.user.phone}: {str(e)}")
    
    logger.info(f"Sent {sent_count} expiry notifications")
    return f"Sent {sent_count} expiry notifications"


@shared_task
def calculate_daily_revenue():
    """Calculate daily revenue statistics"""
    today = timezone.now().date()
    
    # Calculate today's revenue
    today_revenue = Transaction.objects.filter(
        created_at__date=today,
        status='completed'
    ).aggregate(
        total=Sum('amount'),
        count=Count('id')
    )
    
    # Store in analytics
    from management.models import Analytics
    
    Analytics.objects.update_or_create(
        metric_type='revenue',
        metric_name='daily_revenue',
        date=today,
        defaults={
            'value': today_revenue['total'] or 0,
            'unit': 'KES'
        }
    )
    
    Analytics.objects.update_or_create(
        metric_type='transactions',
        metric_name='daily_transactions',
        date=today,
        defaults={
            'value': today_revenue['count'] or 0,
            'unit': 'count'
        }
    )
    
    logger.info(f"Calculated daily revenue: KSh {today_revenue['total'] or 0}")
    return f"Daily revenue: KSh {today_revenue['total'] or 0}"


@shared_task
def award_loyalty_points():
    """Award loyalty points for completed transactions"""
    today = timezone.now().date()
    
    # Get today's completed transactions
    transactions = Transaction.objects.filter(
        created_at__date=today,
        status='completed',
        loyalty_points_awarded=False
    )
    
    awarded_count = 0
    
    for transaction in transactions:
        # Calculate points (1 point per KSh 10 spent)
        points = int(transaction.amount / 10)
        
        if points > 0:
            # Award loyalty points
            LoyaltyPoint.objects.create(
                user=transaction.user,
                points=points,
                action_type='earned',
                description=f'Points earned from transaction {transaction.id}',
                reference_id=transaction.id
            )
            
            # Update user total points
            transaction.user.loyalty_points += points
            transaction.user.save()
            
            # Mark transaction as processed
            transaction.loyalty_points_awarded = True
            transaction.save()
            
            awarded_count += 1
    
    logger.info(f"Awarded loyalty points for {awarded_count} transactions")
    return f"Awarded points for {awarded_count} transactions"


@shared_task
def cleanup_old_logs():
    """Clean up old system logs"""
    from management.models import SystemLog
    
    # Delete logs older than 30 days
    cutoff_date = timezone.now() - timedelta(days=30)
    
    deleted_count = SystemLog.objects.filter(
        timestamp__lt=cutoff_date
    ).delete()[0]
    
    logger.info(f"Deleted {deleted_count} old system logs")
    return f"Deleted {deleted_count} old system logs"


@shared_task
def generate_user_statistics():
    """Generate user statistics"""
    from management.models import Analytics
    
    today = timezone.now().date()
    
    # Calculate user statistics
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    new_users_today = User.objects.filter(date_joined__date=today).count()
    
    # Store in analytics
    Analytics.objects.update_or_create(
        metric_type='users',
        metric_name='total_users',
        date=today,
        defaults={'value': total_users}
    )
    
    Analytics.objects.update_or_create(
        metric_type='users',
        metric_name='active_users',
        date=today,
        defaults={'value': active_users}
    )
    
    Analytics.objects.update_or_create(
        metric_type='users',
        metric_name='new_users_today',
        date=today,
        defaults={'value': new_users_today}
    )
    
    logger.info(f"Generated user statistics: {total_users} total, {active_users} active, {new_users_today} new")
    return f"User stats: {total_users} total, {active_users} active, {new_users_today} new"


@shared_task
def process_failed_transactions():
    """Process failed transactions and retry if necessary"""
    from payments.mpesa import MpesaService
    
    # Get failed transactions from last hour
    one_hour_ago = timezone.now() - timedelta(hours=1)
    failed_transactions = Transaction.objects.filter(
        status='failed',
        created_at__gte=one_hour_ago
    )
    
    retry_count = 0
    
    for transaction in failed_transactions:
        # Check if we should retry (max 3 attempts)
        retry_attempts = transaction.callback_data.get('retry_attempts', 0)
        
        if retry_attempts < 3:
            # Check M-Pesa status
            checkout_request_id = transaction.callback_data.get('checkout_request_id')
            if checkout_request_id:
                mpesa_service = MpesaService()
                result = mpesa_service.check_transaction_status(checkout_request_id)
                
                if result['success'] and result['status'] == 'completed':
                    # Transaction actually succeeded, update status
                    transaction.status = 'completed'
                    transaction.mpesa_transaction_id = result['mpesa_receipt']
                    
                    # Create subscription
                    plan_id = transaction.callback_data.get('plan_id')
                    if plan_id:
                        from .models import InternetPlan
                        plan = InternetPlan.objects.get(id=plan_id)
                        subscription = Subscription.objects.create(
                            user=transaction.user,
                            plan=plan,
                            status='active',
                            starts_at=timezone.now(),
                            expires_at=timezone.now() + timedelta(minutes=plan.duration_minutes)
                        )
                        transaction.subscription = subscription
                    
                    transaction.save()
                    retry_count += 1
                    logger.info(f"Recovered failed transaction {transaction.id}")
                else:
                    # Update retry count
                    transaction.callback_data['retry_attempts'] = retry_attempts + 1
                    transaction.save()
    
    logger.info(f"Processed {failed_transactions.count()} failed transactions, recovered {retry_count}")
    return f"Processed {failed_transactions.count()} failed transactions, recovered {retry_count}"
