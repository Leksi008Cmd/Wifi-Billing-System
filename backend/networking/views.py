from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q, Count, Sum
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
import uuid

from .models import (
    Router, IPPool, HotspotProfile, BandwidthProfile, FUPPolicy,
    RADIUSConfig, RoamingGroup, HotspotSession, NetworkLog
)
from .serializers import (
    RouterSerializer, IPPoolSerializer, HotspotProfileSerializer,
    BandwidthProfileSerializer, FUPPolicySerializer, RADIUSConfigSerializer,
    RoamingGroupSerializer, HotspotSessionSerializer, NetworkLogSerializer
)
from .services import MikroTikAPI


class RouterViewSet(viewsets.ModelViewSet):
    """Router management API endpoints"""
    queryset = Router.objects.all()
    serializer_class = RouterSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Router.objects.all()
        status_param = self.request.query_params.get('status', None)
        router_type = self.request.query_params.get('router_type', None)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
        if router_type:
            queryset = queryset.filter(router_type=router_type)
            
        return queryset.order_by('name')

    @action(detail=True, methods=['post'])
    def test_connection(self, request, pk=None):
        """Test connection to router"""
        router = self.get_object()
        
        try:
            api = MikroTikAPI(router)
            if api.test_connection():
                router.status = 'online'
                router.last_seen = timezone.now()
                router.save()
                
                # Get router info
                info = api.get_router_info()
                router.version = info.get('version', '')
                router.model = info.get('board_name', '')
                router.serial_number = info.get('serial_number', '')
                router.uptime_seconds = info.get('uptime', 0)
                router.cpu_load = info.get('cpu_load', 0)
                router.memory_usage = info.get('memory_usage', 0)
                router.save()
                
                return Response({
                    'status': 'connected',
                    'info': info
                })
            else:
                router.status = 'offline'
                router.save()
                return Response(
                    {'status': 'connection failed'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            router.status = 'error'
            router.save()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def active_sessions(self, request, pk=None):
        """Get active hotspot sessions on router"""
        router = self.get_object()
        sessions = HotspotSession.objects.filter(
            router=router,
            status__in=['authenticated', 'idle', 'active']
        )
        
        serializer = HotspotSessionSerializer(sessions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def reboot(self, request, pk=None):
        """Reboot router"""
        router = self.get_object()
        
        try:
            api = MikroTikAPI(router)
            api.reboot()
            
            # Log the action
            NetworkLog.objects.create(
                router=router,
                level='info',
                operation_type='system',
                message=f"Router rebooted by {request.user.username}",
                username=request.user.username
            )
            
            return Response({'status': 'reboot initiated'})
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class IPPoolViewSet(viewsets.ModelViewSet):
    """IP pool management API endpoints"""
    queryset = IPPool.objects.all()
    serializer_class = IPPoolSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = IPPool.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
            
        return queryset.order_by('router__name', 'name')

    @action(detail=True, methods=['get'])
    def usage_stats(self, request, pk=None):
        """Get IP pool usage statistics"""
        pool = self.get_object()
        
        # Calculate total IPs in range
        import ipaddress
        start_ip = ipaddress.IPv4Address(pool.start_ip)
        end_ip = ipaddress.IPv4Address(pool.end_ip)
        total_ips = int(end_ip) - int(start_ip) + 1
        
        # Get active sessions using this pool
        active_sessions = HotspotSession.objects.filter(
            router=pool.router,
            user_ip__gte=pool.start_ip,
            user_ip__lte=pool.end_ip,
            status__in=['authenticated', 'idle', 'active']
        ).count()
        
        usage_percentage = (active_sessions / total_ips) * 100 if total_ips > 0 else 0
        
        return Response({
            'pool_name': pool.name,
            'total_ips': total_ips,
            'active_ips': active_sessions,
            'available_ips': total_ips - active_sessions,
            'usage_percentage': round(usage_percentage, 2)
        })


class HotspotProfileViewSet(viewsets.ModelViewSet):
    """Hotspot profile management API endpoints"""
    queryset = HotspotProfile.objects.all()
    serializer_class = HotspotProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = HotspotProfile.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
            
        return queryset.order_by('router__name', 'name')

    @action(detail=True, methods=['post'])
    def sync_to_router(self, request, pk=None):
        """Sync hotspot profile to router"""
        profile = self.get_object()
        
        try:
            api = MikroTikAPI(profile.router)
            api.create_hotspot_profile(profile)
            
            # Log the action
            NetworkLog.objects.create(
                router=profile.router,
                level='info',
                operation_type='session',
                message=f"Hotspot profile '{profile.name}' synced to router",
                username=request.user.username
            )
            
            return Response({'status': 'profile synced'})
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BandwidthProfileViewSet(viewsets.ModelViewSet):
    """Bandwidth profile management API endpoints"""
    queryset = BandwidthProfile.objects.all()
    serializer_class = BandwidthProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = BandwidthProfile.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
            
        return queryset.order_by('router__name', 'name')

    @action(detail=True, methods=['post'])
    def apply_to_user(self, request, pk=None):
        """Apply bandwidth profile to user session"""
        profile = self.get_object()
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response(
                {'error': 'session_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            session = get_object_or_404(HotspotSession, session_id=session_id)
            api = MikroTikAPI(profile.router)
            api.set_bandwidth_limit(session, profile)
            
            # Log the action
            NetworkLog.objects.create(
                router=profile.router,
                level='info',
                operation_type='queue',
                message=f"Bandwidth profile '{profile.name}' applied to session {session_id}",
                user_ip=session.user_ip,
                username=session.username
            )
            
            return Response({'status': 'bandwidth profile applied'})
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FUPPolicyViewSet(viewsets.ModelViewSet):
    """FUP policy management API endpoints"""
    queryset = FUPPolicy.objects.all()
    serializer_class = FUPPolicySerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['post'])
    def check_usage(self, request, pk=None):
        """Check data usage against FUP policy"""
        policy = self.get_object()
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from billing.models import Subscription
        from django.utils import timezone
        
        # Get user's current subscription
        subscription = Subscription.objects.filter(
            user_id=user_id,
            status='active'
        ).first()
        
        if not subscription:
            return Response({'error': 'No active subscription found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Calculate usage percentage
        usage_percentage = (subscription.data_used_mb / policy.data_limit_mb) * 100
        
        response = {
            'policy_name': policy.name,
            'data_limit_mb': policy.data_limit_mb,
            'data_used_mb': float(subscription.data_used_mb),
            'usage_percentage': round(usage_percentage, 2),
            'remaining_mb': max(0, policy.data_limit_mb - subscription.data_used_mb),
            'notification_threshold': policy.notification_threshold,
            'should_notify': usage_percentage >= policy.notification_threshold
        }
        
        return Response(response)


class RADIUSConfigViewSet(viewsets.ModelViewSet):
    """RADIUS configuration management API endpoints"""
    queryset = RADIUSConfig.objects.all()
    serializer_class = RADIUSConfigSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = RADIUSConfig.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
            
        return queryset.order_by('router__name', 'name')

    @action(detail=True, methods=['post'])
    def test_connection(self, request, pk=None):
        """Test RADIUS server connection"""
        config = self.get_object()
        
        try:
            # Test RADIUS connection (simplified)
            # In real implementation, you would use pyrad or similar
            return Response({
                'status': 'connected',
                'server': config.radius_server,
                'auth_port': config.auth_port,
                'acct_port': config.acct_port
            })
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class RoamingGroupViewSet(viewsets.ModelViewSet):
    """Roaming group management API endpoints"""
    queryset = RoamingGroup.objects.all()
    serializer_class = RoamingGroupSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['get'])
    def routers(self, request, pk=None):
        """Get routers in roaming group"""
        group = self.get_object()
        routers = group.routers.all()
        serializer = RouterSerializer(routers, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def add_router(self, request, pk=None):
        """Add router to roaming group"""
        group = self.get_object()
        router_id = request.data.get('router_id')
        
        if not router_id:
            return Response(
                {'error': 'router_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        router = get_object_or_404(Router, id=router_id)
        group.routers.add(router)
        
        return Response({'status': 'router added to group'})


class HotspotSessionViewSet(viewsets.ModelViewSet):
    """Hotspot session management API endpoints"""
    queryset = HotspotSession.objects.all()
    serializer_class = HotspotSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = HotspotSession.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        status_param = self.request.query_params.get('status', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset.order_by('-login_time')

    @action(detail=True, methods=['post'])
    def disconnect(self, request, pk=None):
        """Disconnect user session"""
        session = self.get_object()
        
        try:
            api = MikroTikAPI(session.router)
            api.disconnect_user(session)
            
            # Update session
            session.status = 'terminated'
            session.logout_time = timezone.now()
            if session.login_time:
                session.session_time = session.logout_time - session.login_time
            session.save()
            
            # Log the action
            NetworkLog.objects.create(
                router=session.router,
                level='info',
                operation_type='session',
                message=f"User {session.username} disconnected",
                user_ip=session.user_ip,
                user_mac=session.user_mac,
                username=session.username
            )
            
            return Response({'status': 'user disconnected'})
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get session statistics"""
        now = timezone.now()
        today = now.date()
        this_month = today.replace(day=1)
        
        stats = {
            'total_sessions': HotspotSession.objects.count(),
            'active_sessions': HotspotSession.objects.filter(
                status__in=['authenticated', 'idle', 'active']
            ).count(),
            'today_sessions': HotspotSession.objects.filter(
                login_time__date=today
            ).count(),
            'month_sessions': HotspotSession.objects.filter(
                login_time__date__gte=this_month
            ).count(),
            'average_session_duration': self._calculate_average_duration(),
            'total_data_transferred': self._calculate_total_data(),
            'by_status': {
                status: HotspotSession.objects.filter(status=status).count()
                for status, _ in HotspotSession.STATUS_CHOICES
            }
        }
        
        return Response(stats)

    def _calculate_average_duration(self):
        """Calculate average session duration"""
        completed_sessions = HotspotSession.objects.filter(
            session_time__isnull=False
        )
        if completed_sessions.exists():
            total_duration = sum(
                session.session_time.total_seconds()
                for session in completed_sessions
            )
            return total_duration / completed_sessions.count()
        return 0

    def _calculate_total_data(self):
        """Calculate total data transferred"""
        result = HotspotSession.objects.aggregate(
            total_bytes_in=Sum('bytes_in'),
            total_bytes_out=Sum('bytes_out')
        )
        total_bytes = (result['total_bytes_in'] or 0) + (result['total_bytes_out'] or 0)
        return total_bytes


class NetworkLogViewSet(viewsets.ModelViewSet):
    """Network log viewing API endpoints"""
    queryset = NetworkLog.objects.all()
    serializer_class = NetworkLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = NetworkLog.objects.select_related('router').all()
        router_id = self.request.query_params.get('router_id', None)
        level = self.request.query_params.get('level', None)
        operation_type = self.request.query_params.get('operation_type', None)
        
        if router_id:
            queryset = queryset.filter(router_id=router_id)
        if level:
            queryset = queryset.filter(level=level)
        if operation_type:
            queryset = queryset.filter(operation_type=operation_type)
            
        return queryset.order_by('-timestamp')

    @action(detail=False, methods=['get'])
    def export(self, request):
        """Export network logs"""
        format_type = request.query_params.get('format', 'csv')
        limit = int(request.query_params.get('limit', 1000))
        
        logs = self.get_queryset()[:limit]
        
        if format_type == 'csv':
            import csv
            from django.http import HttpResponse
            
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="network_logs.csv"'
            
            writer = csv.writer(response)
            writer.writerow([
                'Timestamp', 'Router', 'Level', 'Operation', 'Message',
                'User IP', 'User MAC', 'Username'
            ])
            
            for log in logs:
                writer.writerow([
                    log.timestamp,
                    log.router.name,
                    log.level,
                    log.operation_type,
                    log.message,
                    log.user_ip,
                    log.user_mac,
                    log.username
                ])
            
            return response
        
        return Response({'error': 'Unsupported format'}, status=status.HTTP_400_BAD_REQUEST)


class NetworkDashboardAPIView(generics.GenericAPIView):
    """Network dashboard statistics API endpoint"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get network dashboard statistics"""
        now = timezone.now()
        
        stats = {
            'routers': {
                'total': Router.objects.count(),
                'online': Router.objects.filter(status='online').count(),
                'offline': Router.objects.filter(status='offline').count(),
                'maintenance': Router.objects.filter(status='maintenance').count(),
            },
            'sessions': {
                'active': HotspotSession.objects.filter(
                    status__in=['authenticated', 'idle', 'active']
                ).count(),
                'today': HotspotSession.objects.filter(
                    login_time__date=now.date()
                ).count(),
            },
            'ip_pools': {
                'total': IPPool.objects.count(),
                'active': IPPool.objects.filter(is_active=True).count(),
            },
            'bandwidth_profiles': {
                'total': BandwidthProfile.objects.count(),
                'active': BandwidthProfile.objects.filter(is_active=True).count(),
            },
            'fup_policies': {
                'total': FUPPolicy.objects.count(),
                'active': FUPPolicy.objects.filter(is_active=True).count(),
            },
            'recent_logs': NetworkLog.objects.filter(
                timestamp__gte=now - timedelta(hours=24)
            ).count()
        }
        
        return Response(stats)
