from datetime import date
from decimal import Decimal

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
from tenants.models import Tenant

from .models import Rent
from .serializers import (
    GenerateMonthlyRentSerializer,
    RecordPaymentSerializer,
    RentSerializer,
)


@extend_schema(tags=['Rents'])
class RentViewSet(OrganizationFilterMixin, viewsets.ModelViewSet):
    queryset = Rent.objects.select_related(
        'tenant',
        'tenant__bed',
        'tenant__bed__room',
        'tenant__bed__room__property',
    ).all()
    serializer_class = RentSerializer
    organization_field = 'tenant__organization'
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'mine'):
            return [IsAuthenticated(), IsTenantOrAbove()]
        return [IsAuthenticated(), IsManagerOrAbove()]

    def get_queryset(self):
        queryset = Rent.objects.select_related(
            'tenant',
            'tenant__bed',
            'tenant__bed__room',
            'tenant__bed__room__property',
        ).all()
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

        rent_month = self.request.query_params.get('rent_month')
        if rent_month:
            queryset = queryset.filter(rent_month=rent_month)

        property_id = self.request.query_params.get('property')
        if property_id:
            queryset = queryset.filter(tenant__bed__room__property_id=property_id)

        return queryset.order_by('-rent_month', '-created_at')

    @extend_schema(summary='Get rent history for the logged-in tenant')
    @action(detail=False, methods=['get'], url_path='mine')
    def mine(self, request):
        rents = self.get_queryset()
        page = self.paginate_queryset(rents)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(rents, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary='Generate monthly rent records for active tenants',
        request=GenerateMonthlyRentSerializer,
    )
    @action(detail=False, methods=['post'], url_path='generate-monthly')
    def generate_monthly(self, request):
        serializer = GenerateMonthlyRentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rent_month = serializer.validated_data['rent_month']
        due_date = serializer.validated_data['due_date']

        tenants = Tenant.objects.filter(status='ACTIVE')
        if not is_super_admin(request.user):
            organization = getattr(request.user, 'organization', None)
            if organization is None:
                raise ValidationError('User is not assigned to an organization.')
            tenants = tenants.filter(organization=organization)

        created = []
        skipped = []
        for tenant in tenants:
            rent, was_created = Rent.objects.get_or_create(
                tenant=tenant,
                rent_month=rent_month,
                defaults={
                    'amount': tenant.monthly_rent,
                    'due_date': due_date,
                    'status': 'PENDING',
                },
            )
            if was_created:
                created.append(rent)
            else:
                skipped.append(tenant.id)

        return Response(
            {
                'created_count': len(created),
                'skipped_tenant_ids': skipped,
                'rents': RentSerializer(created, many=True, context={'request': request}).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        summary='Record a payment against a rent record',
        request=RecordPaymentSerializer,
    )
    @action(detail=True, methods=['post'], url_path='record-payment')
    def record_payment(self, request, pk=None):
        rent = self.get_object()
        serializer = RecordPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount_paid = serializer.validated_data['amount_paid']
        rent.amount_paid += amount_paid
        rent.paid_date = serializer.validated_data.get('paid_date', date.today())
        if serializer.validated_data.get('remarks'):
            rent.remarks = serializer.validated_data['remarks']

        total_due = rent.amount + rent.late_fee
        if rent.amount_paid >= total_due:
            rent.status = 'PAID'
        elif rent.amount_paid > 0:
            rent.status = 'PARTIAL'
        else:
            rent.status = 'PENDING'

        rent.save()
        return Response(RentSerializer(rent, context={'request': request}).data)
