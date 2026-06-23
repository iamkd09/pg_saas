from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import ROLE_MANAGER, ROLE_OWNER, IsSuperAdmin
from accounts.serializers import (
    AdminCreateOwnerSerializer,
    AdminUserUpdateSerializer,
    UserListSerializer,
)
from organizations.models import Organization
from properties.models import Bed, Property
from tenants.models import Tenant

from .serializers import (
    AdminOrganizationDetailSerializer,
    AdminOrganizationListSerializer,
    OrganizationSerializer,
)

User = get_user_model()


@extend_schema_view(
    list=extend_schema(summary='List all organizations (platform admin)'),
    create=extend_schema(summary='Create an organization (platform admin)'),
    retrieve=extend_schema(summary='Retrieve organization details (platform admin)'),
    partial_update=extend_schema(summary='Update an organization (platform admin)'),
)
@extend_schema(tags=['Admin'])
class AdminOrganizationViewSet(viewsets.ModelViewSet):
    queryset = Organization.objects.all()
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        return Organization.objects.annotate(
            owner_count=Count('user', filter=Q(user__role=ROLE_OWNER), distinct=True),
            property_count=Count('property', distinct=True),
            tenant_count=Count('tenant', filter=Q(tenant__status='ACTIVE'), distinct=True),
        ).order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return AdminOrganizationDetailSerializer
        if self.action == 'list':
            return AdminOrganizationListSerializer
        return OrganizationSerializer


@extend_schema(tags=['Admin'])
class AdminCreateOwnerView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='Create an owner for a new or existing organization',
        request=AdminCreateOwnerSerializer,
        responses={201: UserListSerializer},
    )
    def post(self, request):
        serializer = AdminCreateOwnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserListSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema_view(
    list=extend_schema(summary='List all platform users (platform admin)'),
    retrieve=extend_schema(summary='Retrieve a user (platform admin)'),
    partial_update=extend_schema(summary='Update a user (platform admin)'),
)
@extend_schema(tags=['Admin'])
class AdminUserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related('organization').all()
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_serializer_class(self):
        if self.action in ('partial_update', 'update'):
            return AdminUserUpdateSerializer
        return UserListSerializer

    def get_queryset(self):
        queryset = User.objects.select_related('organization').order_by('-date_joined')
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role.upper())
        organization_id = self.request.query_params.get('organization')
        if organization_id:
            queryset = queryset.filter(organization_id=organization_id)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        return queryset


@extend_schema(tags=['Admin'])
class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(summary='Platform-wide admin dashboard stats')
    def get(self, request):
        return Response({
            'organizations': Organization.objects.count(),
            'users': User.objects.count(),
            'owners': User.objects.filter(role=ROLE_OWNER).count(),
            'managers': User.objects.filter(role=ROLE_MANAGER).count(),
            'tenants': Tenant.objects.filter(status='ACTIVE').count(),
            'properties': Property.objects.count(),
            'beds': Bed.objects.count(),
            'vacant_beds': Bed.objects.filter(status='VACANT').count(),
            'occupied_beds': Bed.objects.filter(status='OCCUPIED').count(),
        })
