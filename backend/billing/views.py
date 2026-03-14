from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.utils import timezone
from django.db.models import Q, Sum, Count, Avg
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
import uuid

from .models import (
    User, InternetPlan, Subscription, Transaction, Advertisement,
    SMSLog, LoyaltyPoint, Lead, SupportTicket
)
from .serializers import (
    UserSerializer, InternetPlanSerializer, SubscriptionSerializer,
    TransactionSerializer, AdvertisementSerializer, SMSLogSerializer,
    LoyaltyPointSerializer, LeadSerializer, SupportTicketSerializer
)


class UserViewSet(viewsets.ModelViewSet):
    """User management API endpoints"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = User.objects.all()
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(phone__icontains=search)
            )
        return queryset

    @action(detail=True, methods=['post'])
    def suspend(self, request, pk=None):
        """Suspend user account"""
        user = self.get_object()
        user.is_active = False
        user.save()
        return Response({'status': 'user suspended'})

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate user account"""
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({'status': 'user activated'})

    @action(detail=True, methods=['get'])
    def subscriptions(self, request, pk=None):
        """Get user subscriptions"""
        user = self.get_object()
        subscriptions = user.subscriptions.all()
        serializer = SubscriptionSerializer(subscriptions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def transactions(self, request, pk=None):
        """Get user transactions"""
        user = self.get_object()
        transactions = user.transactions.all()
        serializer = TransactionSerializer(transactions, many=True)
        return Response(serializer.data)


class InternetPlanViewSet(viewsets.ModelViewSet):
    """Internet plan management API endpoints"""
    queryset = InternetPlan.objects.all()
    serializer_class = InternetPlanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = InternetPlan.objects.filter(is_active=True)
        return queryset.order_by('sort_order', 'price')

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured plans"""
        plans = InternetPlan.objects.filter(is_featured=True, is_active=True)
        serializer = self.get_serializer(plans, many=True)
        return Response(serializer.data)


class SubscriptionViewSet(viewsets.ModelViewSet):
    """Subscription management API endpoints"""
    queryset = Subscription.objects.all()
    serializer_class = SubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Subscription.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        status_param = self.request.query_params.get('status', None)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def extend(self, request, pk=None):
        """Extend subscription"""
        subscription = self.get_object()
        days = request.data.get('days', 1)
        subscription.expires_at += timedelta(days=days)
        subscription.save()
        return Response({'status': 'subscription extended'})

    @action(detail=True, methods=['post'])
    def terminate(self, request, pk=None):
        """Terminate subscription"""
        subscription = self.get_object()
        subscription.status = 'cancelled'
        subscription.save()
        return Response({'status': 'subscription terminated'})


class TransactionViewSet(viewsets.ModelViewSet):
    """Transaction management API endpoints"""
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Transaction.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        status_param = self.request.query_params.get('status', None)
        payment_method = self.request.query_params.get('payment_method', None)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
            
        return queryset.order_by('-created_at')

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get transaction statistics"""
        today = timezone.now().date()
        this_month = today.replace(day=1)
        
        stats = {
            'today_total': Transaction.objects.filter(
                created_at__date=today,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0,
            'month_total': Transaction.objects.filter(
                created_at__date__gte=this_month,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0,
            'today_count': Transaction.objects.filter(
                created_at__date=today
            ).count(),
            'month_count': Transaction.objects.filter(
                created_at__date__gte=this_month
            ).count(),
        }
        
        return Response(stats)

    @action(detail=False, methods=['get'])
    def revenue_chart(self, request):
        """Get revenue data for charts"""
        days = int(request.query_params.get('days', 7))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days-1)
        
        revenue_data = []
        for i in range(days):
            date = start_date + timedelta(days=i)
            daily_revenue = Transaction.objects.filter(
                created_at__date=date,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            revenue_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'revenue': float(daily_revenue)
            })
        
        return Response(revenue_data)


class AdvertisementViewSet(viewsets.ModelViewSet):
    """Advertisement management API endpoints"""
    queryset = Advertisement.objects.all()
    serializer_class = AdvertisementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Advertisement.objects.all()
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        
        if active_only:
            now = timezone.now()
            queryset = queryset.filter(
                is_active=True,
                start_date__lte=now,
                end_date__gte=now
            )
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def record_view(self, request, pk=None):
        """Record advertisement view"""
        ad = self.get_object()
        ad.views_count += 1
        ad.save()
        return Response({'views': ad.views_count})

    @action(detail=True, methods=['post'])
    def record_click(self, request, pk=None):
        """Record advertisement click"""
        ad = self.get_object()
        ad.clicks_count += 1
        ad.save()
        return Response({'clicks': ad.clicks_count})


class SMSLogViewSet(viewsets.ModelViewSet):
    """SMS logging API endpoints"""
    queryset = SMSLog.objects.all()
    serializer_class = SMSLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SMSLog.objects.all()
        status_param = self.request.query_params.get('status', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-created_at')

    @action(detail=False, methods=['post'])
    def send_sms(self, request):
        """Send SMS"""
        recipient = request.data.get('recipient_phone')
        message = request.data.get('message')
        
        if not recipient or not message:
            return Response(
                {'error': 'recipient_phone and message are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create SMS log
        sms_log = SMSLog.objects.create(
            recipient_phone=recipient,
            message=message,
            status='pending'
        )
        
        # Here you would integrate with actual SMS service
        # For now, we'll just mark as sent
        sms_log.status = 'sent'
        sms_log.sent_at = timezone.now()
        sms_log.save()
        
        serializer = SMSLogSerializer(sms_log)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LoyaltyPointViewSet(viewsets.ModelViewSet):
    """Loyalty points management API endpoints"""
    queryset = LoyaltyPoint.objects.all()
    serializer_class = LoyaltyPointSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = LoyaltyPoint.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['get'])
    def user_balance(self, request, pk=None):
        """Get user loyalty points balance"""
        user = get_object_or_404(User, pk=pk)
        
        earned = LoyaltyPoint.objects.filter(
            user=user,
            action_type='earned'
        ).aggregate(total=Sum('points'))['total'] or 0
        
        redeemed = LoyaltyPoint.objects.filter(
            user=user,
            action_type='redeemed'
        ).aggregate(total=Sum('points'))['total'] or 0
        
        balance = earned - redeemed
        
        return Response({
            'user_id': user.id,
            'username': user.username,
            'earned_points': earned,
            'redeemed_points': redeemed,
            'balance': balance
        })

    @action(detail=False, methods=['post'])
    def award_points(self, request):
        """Award loyalty points to user"""
        user_id = request.data.get('user_id')
        points = request.data.get('points')
        description = request.data.get('description', 'Points awarded')
        
        if not user_id or not points:
            return Response(
                {'error': 'user_id and points are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = get_object_or_404(User, pk=user_id)
        
        loyalty_point = LoyaltyPoint.objects.create(
            user=user,
            points=points,
            action_type='earned',
            description=description
        )
        
        # Update user total points
        user.loyalty_points += points
        user.save()
        
        serializer = LoyaltyPointSerializer(loyalty_point)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LeadViewSet(viewsets.ModelViewSet):
    """Lead management API endpoints"""
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Lead.objects.all()
        status_param = self.request.query_params.get('status', None)
        source = self.request.query_params.get('source', None)
        agent_id = self.request.query_params.get('agent_id', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
        if source:
            queryset = queryset.filter(source=source)
        if agent_id:
            queryset = queryset.filter(assigned_agent_id=agent_id)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def assign_agent(self, request, pk=None):
        """Assign lead to agent"""
        lead = self.get_object()
        agent_id = request.data.get('agent_id')
        
        if agent_id:
            agent = get_object_or_404(User, pk=agent_id)
            lead.assigned_agent = agent
            lead.save()
            
        serializer = LeadSerializer(lead)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update lead status"""
        lead = self.get_object()
        new_status = request.data.get('status')
        notes = request.data.get('notes', '')
        
        if new_status:
            lead.status = new_status
            if notes:
                lead.notes = f"{lead.notes}\n\n{timezone.now().strftime('%Y-%m-%d %H:%M')}: {notes}"
            lead.save()
            
        serializer = LeadSerializer(lead)
        return Response(serializer.data)


class SupportTicketViewSet(viewsets.ModelViewSet):
    """Support ticket management API endpoints"""
    queryset = SupportTicket.objects.all()
    serializer_class = SupportTicketSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SupportTicket.objects.all()
        status_param = self.request.query_params.get('status', None)
        priority = self.request.query_params.get('priority', None)
        category = self.request.query_params.get('category', None)
        agent_id = self.request.query_params.get('agent_id', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
        if priority:
            queryset = queryset.filter(priority=priority)
        if category:
            queryset = queryset.filter(category=category)
        if agent_id:
            queryset = queryset.filter(assigned_agent_id=agent_id)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def assign_agent(self, request, pk=None):
        """Assign ticket to agent"""
        ticket = self.get_object()
        agent_id = request.data.get('agent_id')
        
        if agent_id:
            agent = get_object_or_404(User, pk=agent_id)
            ticket.assigned_agent = agent
            ticket.status = 'in_progress'
            ticket.save()
            
        serializer = SupportTicketSerializer(ticket)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve ticket"""
        ticket = self.get_object()
        resolution = request.data.get('resolution', '')
        
        ticket.status = 'resolved'
        ticket.resolution = resolution
        ticket.resolved_at = timezone.now()
        ticket.save()
        
        serializer = SupportTicketSerializer(ticket)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get ticket statistics"""
        stats = {
            'total': SupportTicket.objects.count(),
            'open': SupportTicket.objects.filter(status='open').count(),
            'in_progress': SupportTicket.objects.filter(status='in_progress').count(),
            'resolved': SupportTicket.objects.filter(status='resolved').count(),
            'by_priority': {
                'urgent': SupportTicket.objects.filter(priority='urgent').count(),
                'high': SupportTicket.objects.filter(priority='high').count(),
                'medium': SupportTicket.objects.filter(priority='medium').count(),
                'low': SupportTicket.objects.filter(priority='low').count(),
            },
            'by_category': {
                category: SupportTicket.objects.filter(category=category).count()
                for category, _ in SupportTicket.CATEGORY_CHOICES
            }
        }
        
        return Response(stats)


class DashboardAPIView(generics.GenericAPIView):
    """Dashboard statistics API endpoint"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get dashboard statistics"""
        today = timezone.now().date()
        this_month = today.replace(day=1)
        
        stats = {
            'users': {
                'total': User.objects.count(),
                'active': User.objects.filter(is_active=True).count(),
                'new_this_month': User.objects.filter(
                    date_joined__date__gte=this_month
                ).count(),
            },
            'online_users': {
                'total': Subscription.objects.filter(
                    status='active',
                    expires_at__gt=timezone.now()
                ).count(),
            },
            'revenue': {
                'today': Transaction.objects.filter(
                    created_at__date=today,
                    status='completed'
                ).aggregate(total=Sum('amount'))['total'] or 0,
                'this_month': Transaction.objects.filter(
                    created_at__date__gte=this_month,
                    status='completed'
                ).aggregate(total=Sum('amount'))['total'] or 0,
            },
            'transactions': {
                'today': Transaction.objects.filter(
                    created_at__date=today
                ).count(),
                'this_month': Transaction.objects.filter(
                    created_at__date__gte=this_month
                ).count(),
            },
            'support_tickets': {
                'open': SupportTicket.objects.filter(status='open').count(),
                'in_progress': SupportTicket.objects.filter(status='in_progress').count(),
            },
            'leads': {
                'new': Lead.objects.filter(status='new').count(),
                'this_month': Lead.objects.filter(
                    created_at__date__gte=this_month
                ).count(),
            }
        }
        
        return Response(stats)
