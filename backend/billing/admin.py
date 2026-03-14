from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import (
    User, InternetPlan, Subscription, Transaction, Advertisement,
    SMSLog, LoyaltyPoint, Lead, SupportTicket
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin"""
    list_display = [
        'username', 'email', 'phone', 'first_name', 'last_name',
        'is_active', 'loyalty_points', 'date_joined'
    ]
    list_filter = [
        'is_active', 'is_staff', 'is_premium', 'date_joined'
    ]
    search_fields = ['username', 'email', 'phone', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('WiFi Billing Info', {
            'fields': ('phone', 'device_mac', 'is_premium', 'loyalty_points')
        }),
    )
    
    readonly_fields = ['loyalty_points']


@admin.register(InternetPlan)
class InternetPlanAdmin(admin.ModelAdmin):
    """Internet Plan admin"""
    list_display = [
        'name', 'price', 'duration_minutes', 'speed_limit_mbps',
        'data_limit_mb', 'plan_type', 'is_featured', 'is_active',
        'sort_order'
    ]
    list_filter = [
        'plan_type', 'is_featured', 'is_active', 'created_at'
    ]
    search_fields = ['name', 'description']
    list_editable = ['sort_order', 'is_featured', 'is_active']
    ordering = ['sort_order', 'price']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'description', 'plan_type')
        }),
        ('Pricing & Duration', {
            'fields': ('price', 'duration_minutes', 'sort_order')
        }),
        ('Limits', {
            'fields': ('speed_limit_mbps', 'data_limit_mb')
        }),
        ('Settings', {
            'fields': ('is_featured', 'is_active')
        }),
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Subscription admin"""
    list_display = [
        'id', 'user', 'plan', 'status', 'starts_at',
        'expires_at', 'data_used_mb', 'is_active'
    ]
    list_filter = [
        'status', 'plan', 'created_at', 'expires_at'
    ]
    search_fields = ['user__username', 'user__phone', 'plan__name']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Subscription Info', {
            'fields': ('user', 'plan', 'status')
        }),
        ('Duration', {
            'fields': ('starts_at', 'expires_at')
        }),
        ('Usage', {
            'fields': ('data_used_mb', 'last_activity', 'router_session_id')
        }),
    )
    
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Transaction admin"""
    list_display = [
        'id', 'user', 'subscription', 'amount',
        'payment_method', 'status', 'phone_number',
        'created_at'
    ]
    list_filter = [
        'payment_method', 'status', 'created_at'
    ]
    search_fields = [
        'id', 'user__username', 'user__phone', 'mpesa_transaction_id'
    ]
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Transaction Info', {
            'fields': ('id', 'user', 'subscription', 'amount')
        }),
        ('Payment Details', {
            'fields': ('payment_method', 'status', 'phone_number')
        }),
        ('M-Pesa', {
            'fields': ('mpesa_transaction_id', 'callback_data')
        }),
    )
    
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    """Advertisement admin"""
    list_display = [
        'title', 'is_active', 'start_date', 'end_date',
        'views_count', 'clicks_count', 'created_at'
    ]
    list_filter = [
        'is_active', 'start_date', 'end_date', 'created_at'
    ]
    search_fields = ['title', 'description']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('title', 'description')
        }),
        ('Media', {
            'fields': ('video_url', 'redirect_url')
        }),
        ('Display Settings', {
            'fields': ('display_duration_seconds', 'start_date', 'end_date')
        }),
        ('Statistics', {
            'fields': ('views_count', 'clicks_count')
        }),
    )
    
    readonly_fields = ['views_count', 'clicks_count', 'created_at']


@admin.register(SMSLog)
class SMSLogAdmin(admin.ModelAdmin):
    """SMS Log admin"""
    list_display = [
        'recipient_phone', 'status', 'sms_provider',
        'cost', 'sent_at', 'created_at'
    ]
    list_filter = [
        'status', 'sms_provider', 'sent_at', 'created_at'
    ]
    search_fields = ['recipient_phone', 'message']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('SMS Info', {
            'fields': ('recipient_phone', 'message', 'status')
        }),
        ('Provider Details', {
            'fields': ('sms_provider', 'external_id', 'cost')
        }),
        ('Timestamps', {
            'fields': ('sent_at', 'delivered_at', 'created_at')
        }),
    )
    
    readonly_fields = ['created_at']


@admin.register(LoyaltyPoint)
class LoyaltyPointAdmin(admin.ModelAdmin):
    """Loyalty Point admin"""
    list_display = [
        'user', 'points', 'action_type', 'description',
        'reference_id', 'created_at'
    ]
    list_filter = [
        'action_type', 'created_at'
    ]
    search_fields = [
        'user__username', 'description', 'reference_id'
    ]
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Point Info', {
            'fields': ('user', 'points', 'action_type', 'description')
        }),
        ('Reference', {
            'fields': ('reference_id',)
        }),
    )
    
    readonly_fields = ['created_at']


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    """Lead admin"""
    list_display = [
        'name', 'phone', 'email', 'source', 'status',
        'assigned_agent', 'created_at'
    ]
    list_filter = [
        'source', 'status', 'assigned_agent', 'created_at'
    ]
    search_fields = ['name', 'phone', 'email', 'location']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Contact Info', {
            'fields': ('name', 'phone', 'email', 'location')
        }),
        ('Lead Details', {
            'fields': ('source', 'status', 'assigned_agent')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    """Support Ticket admin"""
    list_display = [
        'ticket_id', 'user', 'subject', 'category',
        'priority', 'status', 'assigned_agent', 'created_at'
    ]
    list_filter = [
        'category', 'priority', 'status', 'assigned_agent', 'created_at'
    ]
    search_fields = [
        'ticket_id', 'user__username', 'subject', 'description'
    ]
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Ticket Info', {
            'fields': ('ticket_id', 'user', 'subject', 'category', 'priority')
        }),
        ('Details', {
            'fields': ('description', 'status', 'assigned_agent')
        }),
        ('Resolution', {
            'fields': ('resolution', 'resolved_at')
        }),
    )
    
    readonly_fields = ['ticket_id', 'created_at', 'updated_at', 'resolved_at']


# Customize admin site
admin.site.site_header = 'WiFi Billing System Administration'
admin.site.site_title = 'WiFi Billing Admin'
admin.site.index_title = 'Welcome to WiFi Billing System Admin Panel'
