from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.permissions import IsOwnerOrAbove
from accounts.serializers import UserProfileSerializer

from .serializers import OrganizationSerializer, RegisterSerializer


@extend_schema(
    tags=['Organizations'],
    summary='Register a new organization and owner account',
    request=RegisterSerializer,
)
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'user': UserProfileSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=['Organizations'],
    summary='Get current organization details',
    responses={200: OrganizationSerializer},
)
class OrganizationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = getattr(request.user, 'organization', None)
        if organization is None:
            return Response(
                {'detail': 'No organization assigned to this account.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(OrganizationSerializer(organization).data)

    @extend_schema(
        summary='Update organization details',
        request=OrganizationSerializer,
        responses={200: OrganizationSerializer},
    )
    def patch(self, request):
        if not IsOwnerOrAbove().has_permission(request, self):
            return Response({'detail': 'Only owners can update organization details.'}, status=403)

        organization = getattr(request.user, 'organization', None)
        if organization is None:
            return Response(
                {'detail': 'No organization assigned to this account.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = OrganizationSerializer(
            organization,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
