from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'analytics', views.AnalyticsViewSet)
router.register(r'reports', views.ReportViewSet)
router.register(r'system-settings', views.SystemSettingsViewSet)
router.register(r'system-logs', views.SystemLogViewSet)
router.register(r'backups', views.BackupViewSet)
router.register(r'notifications', views.NotificationViewSet)
router.register(r'dashboard-widgets', views.DashboardWidgetViewSet)
router.register(r'maintenance-mode', views.MaintenanceModeViewSet)

app_name = 'management'

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', views.ManagementDashboardAPIView.as_view(), name='management-dashboard'),
]
