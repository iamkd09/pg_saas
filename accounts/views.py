from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from accounts.permissions import (
    ROLE_MANAGER,
    ROLE_OWNER,
    ROLE_TENANT,
    IsManagerOrAbove,
    IsOwnerOrAbove,
    is_super_admin,
)

from .models import User
from .serializers import (
    ChangePasswordSerializer,
    CreateManagerSerializer,
    CreateTenantAccountSerializer,
    EmailOrUsernameTokenObtainPairSerializer,
    ProfileUpdateSerializer,
    StaffUserUpdateSerializer,
    UserListSerializer,
    UserProfileSerializer,
)


@extend_schema(
    tags=['Authentication'],
    summary='Obtain JWT access and refresh tokens',
    description=(
        'Log in with either `username` or `email` plus `password`. '
        'You may also pass an email address in the `username` field.'
    ),
)
class LoginView(TokenObtainPairView):
    serializer_class = EmailOrUsernameTokenObtainPairSerializer


@extend_schema(tags=['Accounts'])
class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get current user profile',
        responses={200: UserProfileSerializer},
    )
    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    @extend_schema(
        summary='Update current user profile',
        request=ProfileUpdateSerializer,
        responses={200: UserProfileSerializer},
    )
    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserProfileSerializer(request.user).data)


@extend_schema(tags=['Accounts'])
class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Change current user password',
        request=ChangePasswordSerializer,
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'detail': 'Password updated successfully.'})


@extend_schema_view(
    list=extend_schema(summary='List users in your organization'),
    retrieve=extend_schema(summary='Retrieve a user in your organization'),
    partial_update=extend_schema(summary='Update a staff member in your organization'),
)
@extend_schema(tags=['Accounts'])
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related('organization').all()
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_permissions(self):
        if self.action == 'create_manager':
            return [IsAuthenticated(), IsOwnerOrAbove()]
        if self.action in ('create_tenant_account', 'list', 'retrieve'):
            return [IsAuthenticated(), IsManagerOrAbove()]
        return [IsAuthenticated(), IsOwnerOrAbove()]

    def get_serializer_class(self):
        if self.action in ('create_manager',):
            return CreateManagerSerializer
        if self.action == 'create_tenant_account':
            return CreateTenantAccountSerializer
        if self.action in ('partial_update', 'update'):
            return StaffUserUpdateSerializer
        return UserListSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = User.objects.select_related('organization').order_by('-date_joined')

        if is_super_admin(user):
            organization_id = self.request.query_params.get('organization')
            if organization_id:
                queryset = queryset.filter(organization_id=organization_id)
            return queryset

        organization = getattr(user, 'organization', None)
        if organization is None:
            return queryset.none()

        queryset = queryset.filter(organization=organization)

        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role.upper())

        return queryset

    def get_object(self):
        obj = super().get_object()
        if not is_super_admin(self.request.user) and obj.role == ROLE_OWNER and obj.pk != self.request.user.pk:
            raise PermissionDenied('You cannot modify another owner account.')
        return obj

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.role == ROLE_OWNER and instance.pk != request.user.pk:
            raise PermissionDenied('You cannot modify another owner account.')
        if instance.role not in (ROLE_MANAGER, ROLE_TENANT, ROLE_OWNER):
            raise PermissionDenied('You cannot modify this user.')
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        summary='Create a manager account in your organization',
        request=CreateManagerSerializer,
        responses={201: UserListSerializer},
    )
    @action(detail=False, methods=['post'], url_path='managers')
    def create_manager(self, request):
        organization = getattr(request.user, 'organization', None)
        if organization is None:
            return Response({'detail': 'No organization assigned.'}, status=400)

        serializer = CreateManagerSerializer(
            data=request.data,
            context={'organization': organization},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserListSerializer(user).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary='Create a tenant login account linked to a tenant record',
        request=CreateTenantAccountSerializer,
        responses={201: UserListSerializer},
    )
    @action(detail=False, methods=['post'], url_path='tenant-accounts')
    def create_tenant_account(self, request):
        organization = getattr(request.user, 'organization', None)
        if organization is None:
            return Response({'detail': 'No organization assigned.'}, status=400)

        serializer = CreateTenantAccountSerializer(
            data=request.data,
            context={'organization': organization},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserListSerializer(user).data, status=status.HTTP_201_CREATED)
