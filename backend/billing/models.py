from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.core.validators import RegexValidator
import uuid


class User(AbstractUser):
    """Extended User model for WiFi billing system"""
    phone_regex = RegexValidator(
        regex=r'^07\d{8}$',
        message="Phone number must be in format: 07XXXXXXXX"
    )
    
    phone = models.CharField(
        max_length=10,
        validators=[phone_regex],
        unique=True,
        help_text="Phone number in format 07XXXXXXXX"
    )
    device_mac = models.CharField(
        max_length=17,
        blank=True,
        null=True,
        help_text="MAC address of user device"
    )
    is_premium = models.BooleanField(default=False)
    loyalty_points = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="billing_user_set",
        related_query_name="billing_user",
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="billing_user_set",
        related_query_name="billing_user",
    )

    def __str__(self):
        return f"{self.username} ({self.phone})"

    class Meta:
        db_table = 'billing_users'


class InternetPlan(models.Model):
    """Internet subscription plans"""
    PLAN_TYPES = [
        ('time', 'Time Based'),
        ('data', 'Data Based'),
        ('unlimited', 'Unlimited'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_minutes = models.PositiveIntegerField(
        help_text="Duration in minutes"
    )
    speed_limit_mbps = models.PositiveIntegerField(
        help_text="Speed limit in Mbps"
    )
    data_limit_mb = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Data limit in MB, null for unlimited"
    )
    plan_type = models.CharField(
        max_length=10,
        choices=PLAN_TYPES,
        default='time'
    )
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - KSh {self.price}"

    class Meta:
        db_table = 'billing_plans'
        ordering = ['sort_order', 'price']


class Subscription(models.Model):
    """User subscriptions to internet plans"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(InternetPlan, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    starts_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    data_used_mb = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    last_activity = models.DateTimeField(null=True, blank=True)
    router_session_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.plan.name}"

    @property
    def is_active(self):
        return (
            self.status == 'active' and 
            self.expires_at > timezone.now()
        )

    @property
    def remaining_time(self):
        if self.expires_at > timezone.now():
            return self.expires_at - timezone.now()
        return timezone.timedelta(0)

    class Meta:
        db_table = 'billing_subscriptions'
        ordering = ['-created_at']


class Transaction(models.Model):
    """Payment transactions"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    PAYMENT_METHODS = [
        ('mpesa', 'M-Pesa'),
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('card', 'Card'),
    ]
    
    id = models.CharField(
        max_length=50,
        primary_key=True,
        editable=False
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='transactions'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_METHODS,
        default='mpesa'
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )
    mpesa_transaction_id = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )
    phone_number = models.CharField(max_length=10)
    callback_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.id} - KSh {self.amount}"

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = f"TX{timezone.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'billing_transactions'
        ordering = ['-created_at']


class Advertisement(models.Model):
    """Hotspot advertisements"""
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    # image = models.ImageField(upload_to='advertisements/', null=True, blank=True)
    video_url = models.URLField(blank=True)
    redirect_url = models.URLField(blank=True)
    display_duration_seconds = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    views_count = models.PositiveIntegerField(default=0)
    clicks_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    @property
    def is_currently_active(self):
        now = timezone.now()
        return (
            self.is_active and 
            self.start_date <= now <= self.end_date
        )

    class Meta:
        db_table = 'billing_advertisements'
        ordering = ['-created_at']


class SMSLog(models.Model):
    """SMS communication logs"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
    ]
    
    recipient_phone = models.CharField(max_length=10)
    message = models.TextField()
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )
    sms_provider = models.CharField(max_length=50, default='africastalking')
    external_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    cost = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"SMS to {self.recipient_phone} - {self.status}"

    class Meta:
        db_table = 'billing_sms_logs'
        ordering = ['-created_at']


class LoyaltyPoint(models.Model):
    """Loyalty points transactions"""
    ACTION_TYPES = [
        ('earned', 'Earned'),
        ('redeemed', 'Redeemed'),
        ('expired', 'Expired'),
        ('adjusted', 'Adjusted'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='loyalty_transactions')
    points = models.IntegerField(help_text="Positive for earned, negative for redeemed")
    action_type = models.CharField(max_length=10, choices=ACTION_TYPES)
    description = models.CharField(max_length=200)
    reference_id = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Transaction or subscription ID"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.points} points ({self.action_type})"

    class Meta:
        db_table = 'billing_loyalty_points'
        ordering = ['-created_at']


class Lead(models.Model):
    """Potential customer leads"""
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('interested', 'Interested'),
        ('converted', 'Converted'),
        ('not_interested', 'Not Interested'),
    ]
    
    SOURCE_CHOICES = [
        ('hotspot', 'Hotspot Login'),
        ('website', 'Website'),
        ('referral', 'Referral'),
        ('social', 'Social Media'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    email = models.EmailField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='new')
    notes = models.TextField(blank=True)
    assigned_agent = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_leads'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.phone}"

    class Meta:
        db_table = 'billing_leads'
        ordering = ['-created_at']


class SupportTicket(models.Model):
    """Customer support tickets"""
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    CATEGORY_CHOICES = [
        ('connection', 'Connection Issue'),
        ('payment', 'Payment Issue'),
        ('account', 'Account Issue'),
        ('speed', 'Speed Issue'),
        ('other', 'Other'),
    ]
    
    ticket_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    subject = models.CharField(max_length=200)
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    description = models.TextField()
    resolution = models.TextField(blank=True)
    assigned_agent = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.ticket_id} - {self.subject}"

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            self.ticket_id = f"TK{timezone.now().strftime('%Y%m%d%H%M%S')}"
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'billing_support_tickets'
        ordering = ['-created_at']
