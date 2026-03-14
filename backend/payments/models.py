from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from decimal import Decimal
import uuid

User = get_user_model()


class Share(models.Model):
    """Business shares and partnerships"""
    PARTNER_TYPES = [
        ('individual', 'Individual'),
        ('company', 'Company'),
        ('investor', 'Investor'),
        ('employee', 'Employee'),
    ]
    
    name = models.CharField(max_length=200)
    partner_type = models.CharField(max_length=10, choices=PARTNER_TYPES)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=10, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    share_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Percentage share (e.g., 25.50)"
    )
    initial_investment = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    is_active = models.BooleanField(default=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.share_percentage}%"

    @property
    def monthly_share(self):
        """Calculate monthly share based on revenue"""
        from billing.models import Transaction
        current_month = timezone.now().replace(day=1)
        monthly_revenue = Transaction.objects.filter(
            status='completed',
            created_at__gte=current_month
        ).aggregate(
            total=models.Sum('amount')
        )['total'] or Decimal('0')
        
        return (monthly_revenue * self.share_percentage) / Decimal('100')

    class Meta:
        db_table = 'payments_shares'
        ordering = ['-share_percentage']


class SalesAgent(models.Model):
    """Sales team members"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='sales_profile')
    agent_code = models.CharField(max_length=20, unique=True)
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        help_text="Commission percentage (e.g., 10.50)"
    )
    base_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    target_sales = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    hire_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.agent_code}"

    @property
    def current_month_sales(self):
        """Total sales for current month"""
        from billing.models import Transaction
        current_month = timezone.now().replace(day=1)
        return Transaction.objects.filter(
            user=self.user,
            status='completed',
            created_at__gte=current_month
        ).aggregate(
            total=models.Sum('amount')
        )['total'] or Decimal('0')

    @property
    def current_month_commission(self):
        """Commission for current month"""
        return (self.current_month_sales * self.commission_rate) / Decimal('100')

    @property
    def target_achievement_percentage(self):
        """Percentage of target achieved"""
        if self.target_sales == 0:
            return 0
        return (self.current_month_sales / self.target_sales) * Decimal('100')

    class Meta:
        db_table = 'payments_sales_agents'


class Commission(models.Model):
    """Commission records for sales agents"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ]
    
    agent = models.ForeignKey(SalesAgent, on_delete=models.CASCADE, related_name='commissions')
    transaction = models.ForeignKey(
        'billing.Transaction',
        on_delete=models.CASCADE,
        related_name='commissions'
    )
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    paid_date = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.agent.user.username} - KSh {self.commission_amount}"

    class Meta:
        db_table = 'payments_commissions'
        ordering = ['-created_at']


class Expense(models.Model):
    """Business expenses"""
    CATEGORIES = [
        ('salaries', 'Salaries'),
        ('rent', 'Rent'),
        ('utilities', 'Utilities'),
        ('internet', 'Internet Costs'),
        ('marketing', 'Marketing'),
        ('maintenance', 'Maintenance'),
        ('supplies', 'Office Supplies'),
        ('other', 'Other'),
    ]
    
    description = models.CharField(max_length=200)
    category = models.CharField(max_length=15, choices=CATEGORIES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    expense_date = models.DateField()
    receipt_number = models.CharField(max_length=100, blank=True)
    vendor = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_expenses'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.description} - KSh {self.amount}"

    class Meta:
        db_table = 'payments_expenses'
        ordering = ['-expense_date']


class RevenueShare(models.Model):
    """Revenue distribution records"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('calculated', 'Calculated'),
        ('distributed', 'Distributed'),
        ('cancelled', 'Cancelled'),
    ]
    
    share = models.ForeignKey(Share, on_delete=models.CASCADE, related_name='revenue_distributions')
    period_start = models.DateField()
    period_end = models.DateField()
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2)
    share_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='pending')
    distributed_date = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.share.name} - {self.period_start} to {self.period_end}"

    class Meta:
        db_table = 'payments_revenue_shares'
        ordering = ['-period_start']


class PaymentMethod(models.Model):
    """Available payment methods"""
    METHOD_TYPES = [
        ('mpesa', 'M-Pesa'),
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('card', 'Credit/Debit Card'),
        ('paypal', 'PayPal'),
        ('crypto', 'Cryptocurrency'),
    ]
    
    name = models.CharField(max_length=50)
    method_type = models.CharField(max_length=10, choices=METHOD_TYPES)
    is_active = models.BooleanField(default=True)
    processing_fee_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    fixed_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    description = models.TextField(blank=True)
    config_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def total_fee_percent(self):
        """Total fee percentage including fixed fee converted to percent"""
        return self.processing_fee_percent

    class Meta:
        db_table = 'payments_methods'


class FinancialReport(models.Model):
    """Generated financial reports"""
    REPORT_TYPES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom'),
    ]
    
    report_type = models.CharField(max_length=10, choices=REPORT_TYPES)
    period_start = models.DateField()
    period_end = models.DateField()
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_expenses = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_transactions = models.PositiveIntegerField(default=0)
    active_users = models.PositiveIntegerField(default=0)
    new_users = models.PositiveIntegerField(default=0)
    report_data = models.JSONField(default=dict, blank=True)
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='payments_generated_reports'
    )
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_report_type_display()} - {self.period_start} to {self.period_end}"

    def calculate_metrics(self):
        """Calculate financial metrics"""
        from billing.models import Transaction, User
        from billing.models import Subscription
        
        # Calculate revenue
        revenue = Transaction.objects.filter(
            status='completed',
            created_at__gte=self.period_start,
            created_at__lte=self.period_end
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        
        # Calculate expenses
        expenses = Expense.objects.filter(
            expense_date__gte=self.period_start,
            expense_date__lte=self.period_end
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        
        # Count transactions
        transactions_count = Transaction.objects.filter(
            status='completed',
            created_at__gte=self.period_start,
            created_at__lte=self.period_end
        ).count()
        
        # Count active users
        active_users = Subscription.objects.filter(
            status='active',
            expires_at__gte=timezone.now()
        ).values('user').distinct().count()
        
        # Count new users
        new_users = User.objects.filter(
            date_joined__gte=self.period_start,
            date_joined__lte=self.period_end
        ).count()
        
        self.total_revenue = revenue
        self.total_expenses = expenses
        self.net_profit = revenue - expenses
        self.total_transactions = transactions_count
        self.active_users = active_users
        self.new_users = new_users
        self.save()

    class Meta:
        db_table = 'payments_financial_reports'
        ordering = ['-generated_at']
