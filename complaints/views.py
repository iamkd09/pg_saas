from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import (
    ROLE_TENANT,
    IsManagerOrAbove,
    IsTenantOrAbove,
    is_super_admin,
)
from dashboard.services import get_tenant_for_user
from pg_saas.mixins import OrganizationFilterMixin

from .models import Complaint
from .serializers import ComplaintSerializer


@extend_schema(tags=['Complaints'])
class ComplaintViewSet(OrganizationFilterMixin, viewsets.ModelViewSet):
    queryset = Complaint.objects.select_related('tenant').all()
    serializer_class = ComplaintSerializer
    organization_field = 'tenant__organization'

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'mine', 'create'):
            return [IsAuthenticated(), IsTenantOrAbove()]
        return [IsAuthenticated(), IsManagerOrAbove()]

    def get_queryset(self):
        queryset = Complaint.objects.select_related('tenant').all()
        user = self.request.user

        if is_super_admin(user):
            pass
        elif user.role == ROLE_TENANT:
            tenant = get_tenant_for_user(user)
            if tenant is None:
                return queryset.none()
            queryset = queryset.filter(tenant=tenant)
        else:
            queryset = self.filter_queryset_by_organization(queryset)

        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())

        tenant_id = self.request.query_params.get('tenant')
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        if user.role == ROLE_TENANT:
            tenant = get_tenant_for_user(user)
            if tenant is None:
                raise ValidationError('No tenant profile linked to this account.')
            serializer.save(tenant=tenant)
            return
        serializer.save()

    @extend_schema(summary='List complaints for the logged-in tenant')
    @action(detail=False, methods=['get'], url_path='mine')
    def mine(self, request):
        complaints = self.get_queryset()
        page = self.paginate_queryset(complaints)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(complaints, many=True)
        return Response(serializer.data)
