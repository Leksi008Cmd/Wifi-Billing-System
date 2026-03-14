from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'routers', views.RouterViewSet)
router.register(r'ip-pools', views.IPPoolViewSet)
router.register(r'hotspot-profiles', views.HotspotProfileViewSet)
router.register(r'bandwidth-profiles', views.BandwidthProfileViewSet)
router.register(r'fup-policies', views.FUPPolicyViewSet)
router.register(r'radius-configs', views.RADIUSConfigViewSet)
router.register(r'roaming-groups', views.RoamingGroupViewSet)
router.register(r'hotspot-sessions', views.HotspotSessionViewSet)
router.register(r'network-logs', views.NetworkLogViewSet)

app_name = 'networking'

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', views.NetworkDashboardAPIView.as_view(), name='network-dashboard'),
]
