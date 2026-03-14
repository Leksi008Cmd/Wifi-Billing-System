from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import datetime, timedelta
import uuid

from .models import Share, SalesAgent, Commission, Expense, RevenueShare, PaymentMethod, FinancialReport
from .serializers import (
    ShareSerializer, SalesAgentSerializer, CommissionSerializer,
    ExpenseSerializer, RevenueShareSerializer, PaymentMethodSerializer,
    FinancialReportSerializer
)


class ShareViewSet(viewsets.ModelViewSet):
    """Business shares management API endpoints"""
    queryset = Share.objects.all()
    serializer_class = ShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Share.objects.all()
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        
        if active_only:
            queryset = queryset.filter(is_active=True)
            
        return queryset.order_by('-share_percentage')

    @action(detail=True, methods=['get'])
    def monthly_share(self, request, pk=None):
        """Calculate monthly share for a partner"""
        share = self.get_object()
        monthly_share = share.monthly_share
        return Response({
            'share_id': share.id,
            'partner_name': share.name,
            'share_percentage': share.share_percentage,
            'monthly_share': float(monthly_share)
        })

    @action(detail=False, methods=['get'])
    def distribution_report(self, request):
        """Get revenue distribution report"""
        current_month = timezone.now().replace(day=1)
        shares = Share.objects.filter(is_active=True)
        
        total_revenue = 0
        distributions = []
        
        for share in shares:
            monthly_share = share.monthly_share
            total_revenue += monthly_share
            
            distributions.append({
                'partner': share.name,
                'percentage': share.share_percentage,
                'amount': float(monthly_share)
            })
        
        return Response({
            'period': current_month.strftime('%B %Y'),
            'total_revenue': float(total_revenue),
            'distributions': distributions
        })


class SalesAgentViewSet(viewsets.ModelViewSet):
    """Sales team management API endpoints"""
    queryset = SalesAgent.objects.all()
    serializer_class = SalesAgentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SalesAgent.objects.select_related('user').all()
        status_param = self.request.query_params.get('status', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['get'])
    def performance(self, request, pk=None):
        """Get agent performance metrics"""
        agent = self.get_object()
        
        # Get last 6 months performance
        performance_data = []
        for i in range(6):
            month_date = timezone.now().replace(day=1) - timedelta(days=i*30)
            month_start = month_date.replace(day=1)
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            monthly_sales = agent.user.transactions.filter(
                status='completed',
                created_at__date__gte=month_start,
                created_at__date__lte=month_end
            ).aggregate(
                total=Sum('amount'),
                count=Count('id')
            )
            
            performance_data.append({
                'month': month_start.strftime('%Y-%m'),
                'sales': float(monthly_sales['total'] or 0),
                'transactions': monthly_sales['count'] or 0,
                'commission': float((monthly_sales['total'] or 0) * agent.commission_rate / 100)
            })
        
        return Response({
            'agent': agent.user.get_full_name() or agent.user.username,
            'current_month_sales': float(agent.current_month_sales),
            'current_month_commission': float(agent.current_month_commission),
            'target_achievement': float(agent.target_achievement_percentage),
            'performance_history': performance_data
        })

    @action(detail=True, methods=['post'])
    def calculate_commission(self, request, pk=None):
        """Calculate commission for agent"""
        agent = self.get_object()
        transaction_id = request.data.get('transaction_id')
        
        if not transaction_id:
            return Response(
                {'error': 'transaction_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from billing.models import Transaction
        transaction = get_object_or_404(Transaction, id=transaction_id)
        
        commission_amount = (transaction.amount * agent.commission_rate) / 100
        
        commission = Commission.objects.create(
            agent=agent,
            transaction=transaction,
            commission_amount=commission_amount,
            commission_rate=agent.commission_rate
        )
        
        serializer = CommissionSerializer(commission)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommissionViewSet(viewsets.ModelViewSet):
    """Commission management API endpoints"""
    queryset = Commission.objects.all()
    serializer_class = CommissionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Commission.objects.select_related('agent__user', 'transaction').all()
        agent_id = self.request.query_params.get('agent_id', None)
        status_param = self.request.query_params.get('status', None)
        
        if agent_id:
            queryset = queryset.filter(agent_id=agent_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve commission"""
        commission = self.get_object()
        commission.status = 'approved'
        commission.save()
        return Response({'status': 'commission approved'})

    @action(detail=True, methods=['post'])
    def mark_paid(self, request, pk=None):
        """Mark commission as paid"""
        commission = self.get_object()
        payment_reference = request.data.get('payment_reference', '')
        
        commission.status = 'paid'
        commission.paid_date = timezone.now()
        commission.payment_reference = payment_reference
        commission.save()
        
        return Response({'status': 'commission marked as paid'})


class ExpenseViewSet(viewsets.ModelViewSet):
    """Expense management API endpoints"""
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Expense.objects.all()
        category = self.request.query_params.get('category', None)
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if category:
            queryset = queryset.filter(category=category)
        if start_date:
            queryset = queryset.filter(expense_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(expense_date__lte=end_date)
            
        return queryset.order_by('-expense_date')

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get expense summary by category"""
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = self.get_queryset()
        
        summary = {}
        for category, _ in Expense.CATEGORIES:
            category_expenses = queryset.filter(category=category)
            summary[category] = {
                'total': float(category_expenses.aggregate(total=Sum('amount'))['total'] or 0),
                'count': category_expenses.count()
            }
        
        total_expenses = queryset.aggregate(total=Sum('amount'))['total'] or 0
        
        return Response({
            'period': f"{start_date} to {end_date}" if start_date and end_date else "All time",
            'total_expenses': float(total_expenses),
            'by_category': summary
        })


class RevenueShareViewSet(viewsets.ModelViewSet):
    """Revenue share distribution API endpoints"""
    queryset = RevenueShare.objects.all()
    serializer_class = RevenueShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = RevenueShare.objects.select_related('share').all()
        status_param = self.request.query_params.get('status', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-period_start')

    @action(detail=False, methods=['post'])
    def calculate_distributions(self, request):
        """Calculate revenue distributions for all active shares"""
        period_start = request.data.get('period_start')
        period_end = request.data.get('period_end')
        
        if not period_start or not period_end:
            return Response(
                {'error': 'period_start and period_end are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from billing.models import Transaction
        
        # Calculate total revenue for the period
        total_revenue = Transaction.objects.filter(
            status='completed',
            created_at__date__gte=period_start,
            created_at__date__lte=period_end
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Create distributions for all active shares
        distributions = []
        for share in Share.objects.filter(is_active=True):
            share_amount = (total_revenue * share.share_percentage) / 100
            
            distribution = RevenueShare.objects.create(
                share=share,
                period_start=period_start,
                period_end=period_end,
                total_revenue=total_revenue,
                share_amount=share_amount,
                status='calculated'
            )
            
            distributions.append(distribution)
        
        serializer = RevenueShareSerializer(distributions, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PaymentMethodViewSet(viewsets.ModelViewSet):
    """Payment method management API endpoints"""
    queryset = PaymentMethod.objects.all()
    serializer_class = PaymentMethodSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        queryset = PaymentMethod.objects.all()
        
        if active_only:
            queryset = queryset.filter(is_active=True)
            
        return queryset.order_by('name')


class FinancialReportViewSet(viewsets.ModelViewSet):
    """Financial reports API endpoints"""
    queryset = FinancialReport.objects.all()
    serializer_class = FinancialReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = FinancialReport.objects.select_related('generated_by').all()
        report_type = self.request.query_params.get('report_type', None)
        
        if report_type:
            queryset = queryset.filter(report_type=report_type)
            
        return queryset.order_by('-generated_at')

    @action(detail=False, methods=['post'])
    def generate_report(self, request):
        """Generate financial report"""
        report_type = request.data.get('report_type')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if not all([report_type, start_date, end_date]):
            return Response(
                {'error': 'report_type, start_date, and end_date are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create report
        report = FinancialReport.objects.create(
            report_type=report_type,
            period_start=start_date,
            period_end=end_date,
            generated_by=request.user
        )
        
        # Calculate metrics
        report.calculate_metrics()
        
        serializer = FinancialReportSerializer(report)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        """Get financial dashboard statistics"""
        today = timezone.now().date()
        this_month = today.replace(day=1)
        last_month = (this_month - timedelta(days=1)).replace(day=1)
        
        # Revenue stats
        today_revenue = Expense.objects.filter(expense_date=today).aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        month_revenue = Expense.objects.filter(
            expense_date__gte=this_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        last_month_revenue = Expense.objects.filter(
            expense_date__gte=last_month,
            expense_date__lt=this_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Expense stats
        today_expenses = Expense.objects.filter(expense_date=today).aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        month_expenses = Expense.objects.filter(
            expense_date__gte=this_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Agent performance
        active_agents = SalesAgent.objects.filter(status='active').count()
        total_commissions = Commission.objects.filter(
            status='paid',
            paid_date__gte=this_month
        ).aggregate(total=Sum('commission_amount'))['total'] or 0
        
        stats = {
            'revenue': {
                'today': float(today_revenue),
                'this_month': float(month_revenue),
                'last_month': float(last_month_revenue),
                'growth': float(month_revenue - last_month_revenue) if last_month_revenue else 0
            },
            'expenses': {
                'today': float(today_expenses),
                'this_month': float(month_expenses)
            },
            'agents': {
                'active_count': active_agents,
                'monthly_commissions': float(total_commissions)
            },
            'profit': {
                'this_month': float(month_revenue - month_expenses)
            }
        }
        
        return Response(stats)


class FinanceDashboardAPIView(generics.GenericAPIView):
    """Finance dashboard statistics API endpoint"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get finance dashboard statistics"""
        today = timezone.now().date()
        this_month = today.replace(day=1)
        
        # Revenue stats
        from billing.models import Transaction
        today_revenue = Transaction.objects.filter(
            created_at__date=today,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        month_revenue = Transaction.objects.filter(
            created_at__date__gte=this_month,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Expense stats
        month_expenses = Expense.objects.filter(
            expense_date__gte=this_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Share distributions
        pending_distributions = RevenueShare.objects.filter(status='pending').count()
        
        # Agent stats
        active_agents = SalesAgent.objects.filter(status='active').count()
        
        stats = {
            'revenue': {
                'today': float(today_revenue),
                'month': float(month_revenue)
            },
            'expenses': {
                'month': float(month_expenses)
            },
            'profit': {
                'month': float(month_revenue - month_expenses)
            },
            'shares': {
                'pending_distributions': pending_distributions
            },
            'sales_team': {
                'active_agents': active_agents
            }
        }
        
        return Response(stats)
