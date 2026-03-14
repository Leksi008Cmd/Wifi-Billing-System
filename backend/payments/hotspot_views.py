from rest_framework import viewsets, generics, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils import timezone
from django.db.models import Sum, Count
from django.shortcuts import get_object_or_404
from decimal import Decimal
import uuid

from billing.models import User, InternetPlan, Subscription, Transaction
from billing.serializers import HotspotPlanSerializer, HotspotTransactionSerializer
from .mpesa import MpesaService


class HotspotPlanViewSet(viewsets.ReadOnlyModelViewSet):
    """Hotspot plan API endpoints (public access)"""
    queryset = InternetPlan.objects.filter(is_active=True)
    serializer_class = HotspotPlanSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = InternetPlan.objects.filter(is_active=True)
        return queryset.order_by('sort_order', 'price')


@api_view(['POST'])
@permission_classes([AllowAny])
def initiate_payment(request):
    """Initiate M-Pesa payment for hotspot plan"""
    serializer = HotspotTransactionSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    plan_id = serializer.validated_data['plan_id']
    phone_number = serializer.validated_data['phone_number']
    email = serializer.validated_data.get('email', '')
    amount = serializer.validated_data['amount']
    
    try:
        # Get plan
        plan = get_object_or_404(InternetPlan, id=plan_id, is_active=True)
        
        # Verify amount matches plan price
        if Decimal(str(amount)) != plan.price:
            return Response(
                {'error': f'Amount mismatch. Plan costs KSh {plan.price}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get or create user
        user, created = User.objects.get_or_create(
            username=phone_number,
            defaults={
                'phone': phone_number,
                'email': email,
                'is_active': True
            }
        )
        
        if not created and email and not user.email:
            user.email = email
            user.save()
        
        # Create transaction
        transaction = Transaction.objects.create(
            user=user,
            amount=plan.price,
            payment_method='mpesa',
            status='pending',
            phone_number=phone_number,
            callback_data={
                'plan_id': plan.id,
                'plan_name': plan.name
            }
        )
        
        # Initiate M-Pesa STK Push
        mpesa_service = MpesaService()
        mpesa_result = mpesa_service.initiate_stk_push(
            phone_number=phone_number,
            amount=plan.price,
            account_reference=f"WIFI-{transaction.id}",
            transaction_desc=f"{plan.name} - WiFi Plan"
        )
        
        if mpesa_result['success']:
            # Update transaction with M-Pesa details
            transaction.callback_data.update({
                'merchant_request_id': mpesa_result['merchant_request_id'],
                'checkout_request_id': mpesa_result['checkout_request_id']
            })
            transaction.save()
            
            return Response({
                'success': True,
                'transaction_id': transaction.id,
                'checkout_request_id': mpesa_result['checkout_request_id'],
                'customer_message': mpesa_result['customer_message'],
                'plan': {
                    'id': plan.id,
                    'name': plan.name,
                    'price': float(plan.price),
                    'duration_minutes': plan.duration_minutes
                }
            })
        else:
            # Mark transaction as failed
            transaction.status = 'failed'
            transaction.save()
            
            return Response({
                'success': False,
                'error': mpesa_result['error']
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response(
            {'error': f'Payment processing error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def check_payment_status(request, transaction_id):
    """Check payment status for hotspot transaction"""
    try:
        transaction = get_object_or_404(Transaction, id=transaction_id)
        
        if transaction.status == 'completed':
            # Get subscription details
            subscription = transaction.subscription
            if subscription:
                return Response({
                    'success': True,
                    'status': 'completed',
                    'subscription': {
                        'id': str(subscription.id),
                        'plan_name': subscription.plan.name,
                        'expires_at': subscription.expires_at.isoformat(),
                        'is_active': subscription.is_active
                    }
                })
            else:
                return Response({
                    'success': True,
                    'status': 'completed',
                    'message': 'Payment completed but subscription not created'
                })
        
        elif transaction.status == 'pending':
            # Check M-Pesa status if we have checkout request ID
            checkout_request_id = transaction.callback_data.get('checkout_request_id')
            if checkout_request_id:
                mpesa_service = MpesaService()
                mpesa_result = mpesa_service.check_transaction_status(checkout_request_id)
                
                if mpesa_result['success'] and mpesa_result['status'] == 'completed':
                    # Update transaction status
                    transaction.status = 'completed'
                    transaction.mpesa_transaction_id = mpesa_result['mpesa_receipt']
                    
                    # Create subscription
                    plan_id = transaction.callback_data.get('plan_id')
                    if plan_id:
                        plan = get_object_or_404(InternetPlan, id=plan_id)
                        subscription = Subscription.objects.create(
                            user=transaction.user,
                            plan=plan,
                            status='active',
                            starts_at=timezone.now(),
                            expires_at=timezone.now() + timezone.timedelta(minutes=plan.duration_minutes)
                        )
                        transaction.subscription = subscription
                    
                    transaction.save()
                    
                    return Response({
                        'success': True,
                        'status': 'completed',
                        'subscription': {
                            'id': str(subscription.id),
                            'plan_name': subscription.plan.name,
                            'expires_at': subscription.expires_at.isoformat(),
                            'is_active': subscription.is_active
                        }
                    })
                elif mpesa_result['success'] and mpesa_result['status'] == 'failed':
                    transaction.status = 'failed'
                    transaction.save()
                    
                    return Response({
                        'success': False,
                        'status': 'failed',
                        'error': mpesa_result['error']
                    })
        
        return Response({
            'success': False,
            'status': transaction.status,
            'message': 'Payment is being processed'
        })
        
    except Exception as e:
        return Response(
            {'error': f'Status check error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def mpesa_callback(request):
    """Handle M-Pesa payment callback"""
    try:
        from .mpesa import handle_mpesa_callback
        
        success, message = handle_mpesa_callback(request)
        
        if success:
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        else:
            return Response(
                {'status': 'error', 'message': message},
                status=status.HTTP_400_BAD_REQUEST
            )
            
    except Exception as e:
        return Response(
            {'status': 'error', 'message': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def hotspot_status(request):
    """Get hotspot system status"""
    try:
        from networking.models import Router, HotspotSession
        
        # Get router status
        online_routers = Router.objects.filter(status='online').count()
        total_routers = Router.objects.count()
        
        # Get active sessions
        active_sessions = HotspotSession.objects.filter(
            status__in=['authenticated', 'idle', 'active']
        ).count()
        
        # Get available plans
        available_plans = InternetPlan.objects.filter(is_active=True).count()
        
        return Response({
            'status': 'online',
            'routers': {
                'online': online_routers,
                'total': total_routers
            },
            'sessions': {
                'active': active_sessions
            },
            'plans': {
                'available': available_plans
            },
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return Response(
            {'status': 'error', 'message': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def user_subscription(request, phone_number):
    """Get user's active subscription"""
    try:
        # Find user by phone number
        user = get_object_or_404(User, phone=phone_number)
        
        # Get active subscription
        subscription = Subscription.objects.filter(
            user=user,
            status='active',
            expires_at__gt=timezone.now()
        ).first()
        
        if subscription:
            return Response({
                'success': True,
                'subscription': {
                    'id': str(subscription.id),
                    'plan_name': subscription.plan.name,
                    'plan_price': float(subscription.plan.price),
                    'starts_at': subscription.starts_at.isoformat(),
                    'expires_at': subscription.expires_at.isoformat(),
                    'is_active': subscription.is_active,
                    'remaining_time': subscription.remaining_time.total_seconds(),
                    'data_used_mb': float(subscription.data_used_mb),
                    'data_limit_mb': subscription.plan.data_limit_mb
                }
            })
        else:
            return Response({
                'success': False,
                'message': 'No active subscription found'
            }, status=status.HTTP_404_NOT_FOUND)
            
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response(
            {'error': f'Error fetching subscription: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
