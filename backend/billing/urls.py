from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import public_views

router = DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'plans', views.InternetPlanViewSet)
router.register(r'subscriptions', views.SubscriptionViewSet)
router.register(r'transactions', views.TransactionViewSet)
router.register(r'advertisements', views.AdvertisementViewSet)
router.register(r'sms', views.SMSLogViewSet)
router.register(r'loyalty-points', views.LoyaltyPointViewSet)
router.register(r'leads', views.LeadViewSet)
router.register(r'tickets', views.SupportTicketViewSet)

app_name = 'billing'

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', views.DashboardAPIView.as_view(), name='dashboard'),
    # Public endpoints (no authentication required)
    path('public/dashboard-stats/', public_views.public_dashboard_stats, name='public_dashboard_stats'),
    path('public/plans/', public_views.public_plans_list, name='public_plans'),
    path('public/recent-transactions/', public_views.public_recent_transactions, name='public_recent_transactions'),
]
