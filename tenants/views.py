from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import (
    ROLE_TENANT,
    IsManagerOrAbove,
    IsTenantOrAbove,
    is_super_admin,
)
from pg_saas.mixins import OrganizationScopedMixin, TenantSelfAccessMixin

from .models import Tenant
from .serializers import (
    AssignBedSerializer,
    CheckoutSerializer,
    TenantSerializer,
)


@extend_schema(tags=['Tenants'])
class TenantViewSet(
    OrganizationScopedMixin,
    TenantSelfAccessMixin,
    viewsets.ModelViewSet,
):
    queryset = Tenant.objects.select_related(
        'bed',
        'bed__room',
        'bed__room__property',
    ).all()
    serializer_class = TenantSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'mine'):
            return [IsAuthenticated(), IsTenantOrAbove()]
        if self.action in ('assign_bed', 'checkout', 'create', 'update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsManagerOrAbove()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Tenant.objects.select_related(
            'bed',
            'bed__room',
            'bed__room__property',
        ).all()

        user = self.request.user
        if is_super_admin(user):
            pass
        elif user.role == ROLE_TENANT:
            queryset = self.filter_for_tenant_role(queryset)
        else:
            queryset = self.filter_queryset_by_organization(queryset)

        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())

        property_id = self.request.query_params.get('property')
        if property_id:
            queryset = queryset.filter(bed__room__property_id=property_id)

        return queryset

    @extend_schema(summary='Get current tenant profile', responses={200: TenantSerializer})
    @action(detail=False, methods=['get'], url_path='mine')
    def mine(self, request):
        tenant = self.get_queryset().first()
        if tenant is None:
            return Response(
                {'detail': 'No tenant profile linked to this account.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(TenantSerializer(tenant, context={'request': request}).data)

    @extend_schema(summary='Assign a vacant bed to a tenant', request=AssignBedSerializer)
    @action(detail=True, methods=['post'], url_path='assign-bed')
    def assign_bed(self, request, pk=None):
        tenant = self.get_object()
        serializer = AssignBedSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        tenant.bed = serializer.validated_data['bed_id']
        tenant.status = 'ACTIVE'
        tenant.save()
        return Response(TenantSerializer(tenant, context={'request': request}).data)

    @extend_schema(summary='Check out a tenant and vacate their bed', request=CheckoutSerializer)
    @action(detail=True, methods=['post'])
    def checkout(self, request, pk=None):
        tenant = self.get_object()
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tenant.status = 'LEFT'
        tenant.leaving_date = serializer.validated_data.get('leaving_date', date.today())
        tenant.save()
        return Response(TenantSerializer(tenant, context={'request': request}).data)
