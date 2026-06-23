from datetime import date

from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    ROLE_MANAGER,
    ROLE_OWNER,
    ROLE_TENANT,
    IsManagerOrAbove,
    is_super_admin,
)
from dashboard.services import _complaint_stats, _occupancy_stats, _rent_stats, _tenant_stats
from organizations.models import Organization
from properties.models import Property
from rents.models import Rent

User = get_user_model()


@extend_schema(tags=['Organizations'])
class OrganizationStatsView(APIView):
    permission_classes = [IsAuthenticated, IsManagerOrAbove]

    @extend_schema(summary='Detailed statistics for the current organization')
    def get(self, request):
        organization = getattr(request.user, 'organization', None)
        if organization is None and not is_super_admin(request.user):
            return Response({'detail': 'No organization assigned to this account.'}, status=404)

        if is_super_admin(request.user) and organization is None:
            organization_id = request.query_params.get('organization')
            if organization_id:
                organization = Organization.objects.filter(pk=organization_id).first()
            if organization is None:
                return Response({'detail': 'Specify organization query param.'}, status=400)

        current_month = date.today().replace(day=1)
        rent_totals = Rent.objects.filter(
            tenant__organization=organization,
            rent_month=current_month,
        ).aggregate(
            total_due=Sum('amount'),
            total_collected=Sum('amount_paid'),
            pending_count=Count('id', filter=Q(status='PENDING')),
            overdue_count=Count('id', filter=Q(status='OVERDUE')),
        )

        return Response({
            'organization': {
                'id': organization.id,
                'name': organization.name,
            },
            'properties': Property.objects.filter(organization=organization).count(),
            'occupancy': _occupancy_stats(organization),
            'tenants': _tenant_stats(organization),
            'complaints': _complaint_stats(organization),
            'rents': _rent_stats(organization),
            'current_month': {
                'rent_month': current_month,
                'total_due': rent_totals['total_due'] or 0,
                'total_collected': rent_totals['total_collected'] or 0,
                'pending_count': rent_totals['pending_count'] or 0,
                'overdue_count': rent_totals['overdue_count'] or 0,
            },
            'staff': {
                'owners': User.objects.filter(organization=organization, role=ROLE_OWNER).count(),
                'managers': User.objects.filter(organization=organization, role=ROLE_MANAGER).count(),
                'tenant_accounts': User.objects.filter(organization=organization, role=ROLE_TENANT).count(),
            },
        })
