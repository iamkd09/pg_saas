from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .admin_views import (
    AdminCreateOwnerView,
    AdminDashboardView,
    AdminOrganizationViewSet,
    AdminUserViewSet,
)
from .notice_views import NoticeViewSet
from .stats_views import OrganizationStatsView
from .views import OrganizationDetailView, RegisterView

router = DefaultRouter()
router.register(r'notices', NoticeViewSet, basename='notices')

admin_router = DefaultRouter()
admin_router.register(r'organizations', AdminOrganizationViewSet, basename='admin-organizations')
admin_router.register(r'users', AdminUserViewSet, basename='admin-users')

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('organization/', OrganizationDetailView.as_view(), name='organization-detail'),
    path('organization/stats/', OrganizationStatsView.as_view(), name='organization-stats'),
    path('admin/owners/', AdminCreateOwnerView.as_view(), name='admin-create-owner'),
    path('admin/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('admin/', include(admin_router.urls)),
] + router.urls
