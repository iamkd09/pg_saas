from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import ALL_ROLES, require_roles

from .services import build_homepage


@extend_schema(
    tags=['Dashboard'],
    summary='Get role-based homepage data',
    description=(
        'Returns dashboard data tailored to the authenticated user\'s role. '
        'OWNER and MANAGER receive organization-wide stats; TENANT receives '
        'their profile, rent, and complaints; SUPER_ADMIN receives platform-wide stats.'
    ),
    responses={
        200: OpenApiResponse(description='Role-specific homepage payload'),
        403: OpenApiResponse(description='User role is not supported'),
    },
)
class HomepageView(APIView):
    permission_classes = [IsAuthenticated, require_roles(*ALL_ROLES)]

    def get(self, request):
        data = build_homepage(request.user)
        if data is None:
            return Response(
                {'detail': 'Your account role is not supported for homepage access.'},
                status=403,
            )
        return Response(data)
