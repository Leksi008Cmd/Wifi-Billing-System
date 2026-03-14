from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Share, SalesAgent, Commission, Expense, RevenueShare, PaymentMethod, FinancialReport

User = get_user_model()


class ShareSerializer(serializers.ModelSerializer):
    """Share serializer"""
    monthly_share = serializers.ReadOnlyField()
    partner_type_display = serializers.SerializerMethodField()
    total_distributed = serializers.SerializerMethodField()

    class Meta:
        model = Share
        fields = [
            'id', 'name', 'partner_type', 'partner_type_display',
            'contact_person', 'phone', 'email', 'address',
            'share_percentage', 'initial_investment', 'is_active',
            'start_date', 'end_date', 'monthly_share',
            'total_distributed', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_partner_type_display(self, obj):
        return dict(Share.PARTNER_TYPES).get(obj.partner_type, obj.partner_type)

    def get_total_distributed(self, obj):
        from django.db.models import Sum
        total = obj.revenue_distributions.filter(status='distributed').aggregate(
            total=Sum('share_amount')
        )['total']
        return float(total) if total else 0


class SalesAgentSerializer(serializers.ModelSerializer):
    """Sales agent serializer"""
    user_name = serializers.ReadOnlyField(source='user.get_full_name')
    user_email = serializers.ReadOnlyField(source='user.email')
    user_phone = serializers.ReadOnlyField(source='user.phone')
    current_month_sales = serializers.ReadOnlyField()
    current_month_commission = serializers.ReadOnlyField()
    target_achievement_percentage = serializers.ReadOnlyField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = SalesAgent
        fields = [
            'id', 'user', 'user_name', 'user_email', 'user_phone',
            'agent_code', 'commission_rate', 'base_salary',
            'target_sales', 'status', 'status_display', 'hire_date',
            'notes', 'current_month_sales', 'current_month_commission',
            'target_achievement_percentage', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return dict(SalesAgent.STATUS_CHOICES).get(obj.status, obj.status)


class CommissionSerializer(serializers.ModelSerializer):
    """Commission serializer"""
    agent_name = serializers.ReadOnlyField(source='agent.user.get_full_name')
    agent_code = serializers.ReadOnlyField(source='agent.agent_code')
    transaction_amount = serializers.ReadOnlyField(source='transaction.amount')
    transaction_id = serializers.ReadOnlyField(source='transaction.id')
    status_display = serializers.SerializerMethodField()
    formatted_commission = serializers.SerializerMethodField()

    class Meta:
        model = Commission
        fields = [
            'id', 'agent', 'agent_name', 'agent_code',
            'transaction', 'transaction_id', 'transaction_amount',
            'commission_amount', 'formatted_commission', 'commission_rate',
            'status', 'status_display', 'paid_date', 'payment_reference',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return dict(Commission.STATUS_CHOICES).get(obj.status, obj.status)

    def get_formatted_commission(self, obj):
        return f"KSh {obj.commission_amount}"


class ExpenseSerializer(serializers.ModelSerializer):
    """Expense serializer"""
    created_by_name = serializers.ReadOnlyField(source='created_by.get_full_name')
    category_display = serializers.SerializerMethodField()
    formatted_amount = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = [
            'id', 'description', 'category', 'category_display',
            'amount', 'formatted_amount', 'expense_date',
            'receipt_number', 'vendor', 'notes', 'created_by',
            'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_category_display(self, obj):
        return dict(Expense.CATEGORIES).get(obj.category, obj.category)

    def get_formatted_amount(self, obj):
        return f"KSh {obj.amount}"


class RevenueShareSerializer(serializers.ModelSerializer):
    """Revenue share serializer"""
    partner_name = serializers.ReadOnlyField(source='share.name')
    partner_percentage = serializers.ReadOnlyField(source='share.share_percentage')
    status_display = serializers.SerializerMethodField()
    formatted_share_amount = serializers.SerializerMethodField()
    period_display = serializers.SerializerMethodField()

    class Meta:
        model = RevenueShare
        fields = [
            'id', 'share', 'partner_name', 'partner_percentage',
            'period_start', 'period_end', 'period_display',
            'total_revenue', 'share_amount', 'formatted_share_amount',
            'status', 'status_display', 'distributed_date',
            'payment_reference', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return dict(RevenueShare.STATUS_CHOICES).get(obj.status, obj.status)

    def get_formatted_share_amount(self, obj):
        return f"KSh {obj.share_amount}"

    def get_period_display(self, obj):
        start = obj.period_start.strftime('%d %b %Y')
        end = obj.period_end.strftime('%d %b %Y')
        return f"{start} - {end}"


class PaymentMethodSerializer(serializers.ModelSerializer):
    """Payment method serializer"""
    method_type_display = serializers.SerializerMethodField()
    total_fee_percent = serializers.ReadOnlyField()
    fee_structure = serializers.SerializerMethodField()

    class Meta:
        model = PaymentMethod
        fields = [
            'id', 'name', 'method_type', 'method_type_display',
            'is_active', 'processing_fee_percent', 'fixed_fee',
            'min_amount', 'max_amount', 'total_fee_percent',
            'fee_structure', 'description', 'config_data',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_method_type_display(self, obj):
        return dict(PaymentMethod.METHOD_TYPES).get(obj.method_type, obj.method_type)

    def get_fee_structure(self, obj):
        if obj.processing_fee_percent > 0 and obj.fixed_fee > 0:
            return f"{obj.processing_fee_percent}% + KSh {obj.fixed_fee}"
        elif obj.processing_fee_percent > 0:
            return f"{obj.processing_fee_percent}%"
        elif obj.fixed_fee > 0:
            return f"KSh {obj.fixed_fee}"
        return "No fees"


class FinancialReportSerializer(serializers.ModelSerializer):
    """Financial report serializer"""
    generated_by_name = serializers.ReadOnlyField(source='generated_by.get_full_name')
    report_type_display = serializers.SerializerMethodField()
    period_display = serializers.SerializerMethodField()
    formatted_amounts = serializers.SerializerMethodField()

    class Meta:
        model = FinancialReport
        fields = [
            'id', 'report_type', 'report_type_display', 'period_start',
            'period_end', 'period_display', 'total_revenue',
            'total_expenses', 'net_profit', 'total_transactions',
            'active_users', 'new_users', 'report_data',
            'generated_by', 'generated_by_name', 'generated_at',
            'formatted_amounts'
        ]
        read_only_fields = ['id', 'generated_at']

    def get_report_type_display(self, obj):
        return dict(FinancialReport.REPORT_TYPES).get(obj.report_type, obj.report_type)

    def get_period_display(self, obj):
        start = obj.period_start.strftime('%d %b %Y')
        end = obj.period_end.strftime('%d %b %Y')
        return f"{start} - {end}"

    def get_formatted_amounts(self, obj):
        return {
            'total_revenue': f"KSh {obj.total_revenue}",
            'total_expenses': f"KSh {obj.total_expenses}",
            'net_profit': f"KSh {obj.net_profit}"
        }


class AgentPerformanceSerializer(serializers.Serializer):
    """Agent performance data serializer"""
    agent_name = serializers.CharField()
    current_month_sales = serializers.DecimalField(max_digits=12, decimal_places=2)
    current_month_commission = serializers.DecimalField(max_digits=12, decimal_places=2)
    target_achievement_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    performance_history = serializers.ListField(
        child=serializers.DictField()
    )


class RevenueDistributionSerializer(serializers.Serializer):
    """Revenue distribution report serializer"""
    period = serializers.CharField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    distributions = serializers.ListField(
        child=serializers.DictField()
    )


class ExpenseSummarySerializer(serializers.Serializer):
    """Expense summary serializer"""
    period = serializers.CharField()
    total_expenses = serializers.DecimalField(max_digits=12, decimal_places=2)
    by_category = serializers.DictField()


class FinanceStatsSerializer(serializers.Serializer):
    """Finance dashboard statistics serializer"""
    revenue = serializers.DictField()
    expenses = serializers.DictField()
    profit = serializers.DictField()
    shares = serializers.DictField()
    sales_team = serializers.DictField()
