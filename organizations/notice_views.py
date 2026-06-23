from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import ROLE_TENANT, IsManagerOrAbove, IsTenantOrAbove, is_super_admin
from pg_saas.mixins import OrganizationScopedMixin

from .models import Notice
from .serializers import NoticeSerializer


@extend_schema(tags=['Notices'])
class NoticeViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = Notice.objects.select_related('created_by', 'organization').all()
    serializer_class = NoticeSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated(), IsTenantOrAbove()]
        return [IsAuthenticated(), IsManagerOrAbove()]

    def get_queryset(self):
        queryset = Notice.objects.select_related('created_by', 'organization').all()
        user = self.request.user

        if is_super_admin(user):
            pass
        elif user.role == ROLE_TENANT:
            organization = getattr(user, 'organization', None)
            if organization is None:
                return queryset.none()
            queryset = queryset.filter(organization=organization, is_active=True)
        else:
            queryset = self.filter_queryset_by_organization(queryset)

        is_active = self.request.query_params.get('is_active')
        if is_active is not None and user.role != ROLE_TENANT:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        return queryset

    def perform_create(self, serializer):
        organization = self.get_organization_for_create()
        serializer.save(organization=organization, created_by=self.request.user)
