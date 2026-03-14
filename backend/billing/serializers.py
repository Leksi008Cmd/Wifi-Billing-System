from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    InternetPlan, Subscription, Transaction, Advertisement,
    SMSLog, LoyaltyPoint, Lead, SupportTicket
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """User serializer"""
    full_name = serializers.ReadOnlyField(source='get_full_name')
    subscription_count = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone', 'device_mac', 'is_premium', 'loyalty_points',
            'is_active', 'date_joined', 'full_name', 'subscription_count',
            'total_spent'
        ]
        read_only_fields = ['id', 'date_joined', 'loyalty_points']

    def get_subscription_count(self, obj):
        return obj.subscriptions.count()

    def get_total_spent(self, obj):
        from django.db.models import Sum
        total = obj.transactions.filter(
            status='completed'
        ).aggregate(total=Sum('amount'))['total']
        return total or 0


class InternetPlanSerializer(serializers.ModelSerializer):
    """Internet plan serializer"""
    formatted_price = serializers.SerializerMethodField()
    duration_display = serializers.SerializerMethodField()

    class Meta:
        model = InternetPlan
        fields = [
            'id', 'name', 'description', 'price', 'duration_minutes',
            'speed_limit_mbps', 'data_limit_mb', 'plan_type',
            'is_active', 'is_featured', 'sort_order',
            'formatted_price', 'duration_display'
        ]

    def get_formatted_price(self, obj):
        return f"KSh {obj.price}"

    def get_duration_display(self, obj):
        """Human readable duration"""
        minutes = obj.duration_minutes
        if minutes < 60:
            return f"{minutes} minutes"
        elif minutes < 1440:  # Less than 24 hours
            hours = minutes // 60
            return f"{hours} hour{'s' if hours > 1 else ''}"
        else:
            days = minutes // 1440
            return f"{days} day{'s' if days > 1 else ''}"


class SubscriptionSerializer(serializers.ModelSerializer):
    """Subscription serializer"""
    plan_name = serializers.ReadOnlyField(source='plan.name')
    plan_price = serializers.ReadOnlyField(source='plan.price')
    username = serializers.ReadOnlyField(source='user.username')
    user_phone = serializers.ReadOnlyField(source='user.phone')
    is_active = serializers.ReadOnlyField()
    remaining_time = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = [
            'id', 'user', 'username', 'user_phone', 'plan', 'plan_name',
            'plan_price', 'status', 'status_display', 'starts_at',
            'expires_at', 'data_used_mb', 'last_activity',
            'router_session_id', 'is_active', 'remaining_time',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_remaining_time(self, obj):
        if obj.expires_at > timezone.now():
            remaining = obj.expires_at - timezone.now()
            days = remaining.days
            hours, remainder = divmod(remaining.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            
            if days > 0:
                return f"{days}d {hours}h {minutes}m"
            elif hours > 0:
                return f"{hours}h {minutes}m"
            else:
                return f"{minutes}m"
        return "Expired"

    def get_status_display(self, obj):
        return dict(Subscription.STATUS_CHOICES).get(obj.status, obj.status)


class TransactionSerializer(serializers.ModelSerializer):
    """Transaction serializer"""
    username = serializers.ReadOnlyField(source='user.username')
    user_phone = serializers.ReadOnlyField(source='user.phone')
    plan_name = serializers.ReadOnlyField(source='subscription.plan.name', allow_null=True)
    status_display = serializers.SerializerMethodField()
    payment_method_display = serializers.SerializerMethodField()
    formatted_amount = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            'id', 'user', 'username', 'user_phone', 'subscription',
            'plan_name', 'amount', 'formatted_amount', 'payment_method',
            'payment_method_display', 'status', 'status_display',
            'mpesa_transaction_id', 'phone_number', 'callback_data',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return dict(Transaction.STATUS_CHOICES).get(obj.status, obj.status)

    def get_payment_method_display(self, obj):
        return dict(Transaction.PAYMENT_METHODS).get(obj.payment_method, obj.payment_method)

    def get_formatted_amount(self, obj):
        return f"KSh {obj.amount}"


class AdvertisementSerializer(serializers.ModelSerializer):
    """Advertisement serializer"""
    is_currently_active = serializers.ReadOnlyField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Advertisement
        fields = [
            'id', 'title', 'description', 'image', 'image_url',
            'video_url', 'redirect_url', 'display_duration_seconds',
            'is_active', 'start_date', 'end_date',
            'views_count', 'clicks_count', 'is_currently_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'views_count', 'clicks_count', 'created_at', 'updated_at']

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
        return None


class SMSLogSerializer(serializers.ModelSerializer):
    """SMS log serializer"""
    status_display = serializers.SerializerMethodField()
    formatted_cost = serializers.SerializerMethodField()

    class Meta:
        model = SMSLog
        fields = [
            'id', 'recipient_phone', 'message', 'status',
            'status_display', 'sms_provider', 'external_id',
            'cost', 'formatted_cost', 'sent_at', 'delivered_at',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_status_display(self, obj):
        return dict(SMSLog.STATUS_CHOICES).get(obj.status, obj.status)

    def get_formatted_cost(self, obj):
        if obj.cost:
            return f"KSh {obj.cost}"
        return "N/A"


class LoyaltyPointSerializer(serializers.ModelSerializer):
    """Loyalty point serializer"""
    username = serializers.ReadOnlyField(source='user.username')
    action_type_display = serializers.SerializerMethodField()

    class Meta:
        model = LoyaltyPoint
        fields = [
            'id', 'user', 'username', 'points', 'action_type',
            'action_type_display', 'description', 'reference_id',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_action_type_display(self, obj):
        return dict(LoyaltyPoint.ACTION_TYPES).get(obj.action_type, obj.action_type)


class LeadSerializer(serializers.ModelSerializer):
    """Lead serializer"""
    assigned_agent_name = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    source_display = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = [
            'id', 'name', 'phone', 'email', 'location', 'source',
            'source_display', 'status', 'status_display', 'notes',
            'assigned_agent', 'assigned_agent_name', 'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_assigned_agent_name(self, obj):
        if obj.assigned_agent:
            return obj.assigned_agent.get_full_name() or obj.assigned_agent.username
        return None

    def get_status_display(self, obj):
        return dict(Lead.STATUS_CHOICES).get(obj.status, obj.status)

    def get_source_display(self, obj):
        return dict(Lead.SOURCE_CHOICES).get(obj.source, obj.source)


class SupportTicketSerializer(serializers.ModelSerializer):
    """Support ticket serializer"""
    username = serializers.ReadOnlyField(source='user.username')
    user_phone = serializers.ReadOnlyField(source='user.phone')
    assigned_agent_name = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    priority_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = [
            'id', 'ticket_id', 'user', 'username', 'user_phone',
            'subject', 'category', 'category_display', 'priority',
            'priority_display', 'status', 'status_display', 'description',
            'resolution', 'assigned_agent', 'assigned_agent_name',
            'created_at', 'updated_at', 'resolved_at'
        ]
        read_only_fields = ['id', 'ticket_id', 'created_at', 'updated_at', 'resolved_at']

    def get_assigned_agent_name(self, obj):
        if obj.assigned_agent:
            return obj.assigned_agent.get_full_name() or obj.assigned_agent.username
        return None

    def get_status_display(self, obj):
        return dict(SupportTicket.STATUS_CHOICES).get(obj.status, obj.status)

    def get_priority_display(self, obj):
        return dict(SupportTicket.PRIORITY_CHOICES).get(obj.priority, obj.priority)

    def get_category_display(self, obj):
        return dict(SupportTicket.CATEGORY_CHOICES).get(obj.category, obj.category)


class HotspotPlanSerializer(serializers.ModelSerializer):
    """Simplified plan serializer for hotspot portal"""
    duration_display = serializers.SerializerMethodField()
    features = serializers.SerializerMethodField()

    class Meta:
        model = InternetPlan
        fields = [
            'id', 'name', 'price', 'duration_minutes',
            'duration_display', 'speed_limit_mbps', 'features'
        ]

    def get_duration_display(self, obj):
        minutes = obj.duration_minutes
        if minutes < 60:
            return f"{minutes} minutes"
        elif minutes < 1440:
            hours = minutes // 60
            return f"{hours} hour{'s' if hours > 1 else ''}"
        else:
            days = minutes // 1440
            return f"{days} day{'s' if days > 1 else ''}"

    def get_features(self, obj):
        features = [
            f"High Speed ({obj.speed_limit_mbps} Mbps)",
            "Unlimited Data" if not obj.data_limit_mb else f"{obj.data_limit_mb}MB Data"
        ]
        return features


class HotspotTransactionSerializer(serializers.Serializer):
    """Hotspot payment transaction serializer"""
    plan_id = serializers.IntegerField()
    phone_number = serializers.CharField(max_length=10)
    email = serializers.EmailField(required=False, allow_blank=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)

    def validate_phone_number(self, value):
        """Validate Kenyan phone number"""
        if not value.startswith('07') or len(value) != 10:
            raise serializers.ValidationError("Phone number must start with 07 and be 10 digits")
        return value

    def validate_plan_id(self, value):
        """Validate plan exists and is active"""
        try:
            plan = InternetPlan.objects.get(id=value, is_active=True)
        except InternetPlan.DoesNotExist:
            raise serializers.ValidationError("Invalid or inactive plan")
        return value
