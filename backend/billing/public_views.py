"""Public views for billing module - accessible without authentication"""

from django.http import JsonResponse
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import timedelta
from .models import User, InternetPlan, Transaction, Subscription


def public_dashboard_stats(request):
    """Public dashboard statistics - no authentication required"""
    try:
        now = timezone.now()
        today = now.date()
        
        # User statistics
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        new_users_today = User.objects.filter(date_joined__date=today).count()
        
        # Revenue statistics
        today_revenue = Transaction.objects.filter(
            created_at__date=today,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Calculate month revenue (last 30 days)
        month_start = today - timedelta(days=30)
        month_revenue = Transaction.objects.filter(
            created_at__date__gte=month_start,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Transaction statistics
        total_transactions = Transaction.objects.filter(status='completed').count()
        
        # Active subscriptions
        active_subscriptions = Subscription.objects.filter(status='active').count()
        
        # Plan statistics
        total_plans = InternetPlan.objects.count()
        active_plans = InternetPlan.objects.filter(is_active=True).count()
        
        return JsonResponse({
            'success': True,
            'data': {
                'users': {
                    'total_users': total_users,
                    'active_users': active_users,
                    'new_users_today': new_users_today,
                },
                'revenue': {
                    'today_revenue': float(today_revenue),
                    'month_revenue': float(month_revenue),
                },
                'transactions': {
                    'total_transactions': total_transactions,
                },
                'subscriptions': {
                    'active_subscriptions': active_subscriptions,
                },
                'plans': {
                    'total_plans': total_plans,
                    'active_plans': active_plans,
                }
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def public_plans_list(request):
    """Public list of internet plans - no authentication required"""
    try:
        plans = InternetPlan.objects.filter(is_active=True).order_by('price')
        
        plans_data = []
        for plan in plans:
            # Format duration display
            if plan.duration_minutes < 60:
                duration_display = f"{plan.duration_minutes} minutes"
            elif plan.duration_minutes < 1440:
                hours = plan.duration_minutes // 60
                duration_display = f"{hours} hour{'s' if hours > 1 else ''}"
            else:
                days = plan.duration_minutes // 1440
                duration_display = f"{days} day{'s' if days > 1 else ''}"
            
            # Create features list
            features = []
            if plan.speed_limit_mbps:
                features.append(f"High Speed ({plan.speed_limit_mbps} Mbps)")
            else:
                features.append("High Speed")
            
            if plan.data_limit_mb:
                features.append(f"{plan.data_limit_mb}MB Data")
            else:
                features.append("Unlimited Data")
            
            plans_data.append({
                'id': plan.id,
                'name': plan.name,
                'price': float(plan.price),
                'duration_minutes': plan.duration_minutes,
                'duration_display': duration_display,
                'speed_limit_mbps': plan.speed_limit_mbps,
                'data_limit_mb': plan.data_limit_mb,
                'description': plan.description,
                'is_featured': plan.is_featured,
                'features': features,
            })
        
        return JsonResponse({
            'success': True,
            'data': plans_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def public_recent_transactions(request):
    """Public recent transactions - no authentication required"""
    try:
        transactions = Transaction.objects.filter(
            status='completed'
        ).order_by('-created_at')[:10]
        
        transactions_data = []
        for transaction in transactions:
            transactions_data.append({
                'id': transaction.id,
                'user': transaction.user.username if transaction.user else 'Unknown',
                'amount': float(transaction.amount),
                'status': transaction.status,
                'payment_method': transaction.payment_method or 'Unknown',
                'created_at': transaction.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'data': transactions_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
