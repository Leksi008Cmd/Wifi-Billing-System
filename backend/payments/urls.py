from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import hotspot_views

router = DefaultRouter()
router.register(r'shares', views.ShareViewSet)
router.register(r'sales-agents', views.SalesAgentViewSet)
router.register(r'commissions', views.CommissionViewSet)
router.register(r'expenses', views.ExpenseViewSet)
router.register(r'revenue-shares', views.RevenueShareViewSet)
router.register(r'payment-methods', views.PaymentMethodViewSet)
router.register(r'financial-reports', views.FinancialReportViewSet)

app_name = 'payments'

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', views.FinanceDashboardAPIView.as_view(), name='finance-dashboard'),
    
    # Hotspot payment endpoints (public access)
    path('hotspot/plans/', hotspot_views.HotspotPlanViewSet.as_view({'get': 'list'}), name='hotspot-plans'),
    path('hotspot/initiate-payment/', hotspot_views.initiate_payment, name='initiate-payment'),
    path('hotspot/check-payment/<str:transaction_id>/', hotspot_views.check_payment_status, name='check-payment-status'),
    path('hotspot/mpesa-callback/', hotspot_views.mpesa_callback, name='mpesa-callback'),
    path('hotspot/status/', hotspot_views.hotspot_status, name='hotspot-status'),
    path('hotspot/subscription/<str:phone_number>/', hotspot_views.user_subscription, name='user-subscription'),
]
