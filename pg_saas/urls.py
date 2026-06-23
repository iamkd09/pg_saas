from django.contrib import admin
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


@extend_schema(
    tags=['Authentication'],
    summary='Obtain JWT access and refresh tokens',
)
class TaggedTokenObtainPairView(TokenObtainPairView):
    pass


@extend_schema(
    tags=['Authentication'],
    summary='Refresh JWT access token',
)
class TaggedTokenRefreshView(TokenRefreshView):
    pass


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('properties.urls')),
    path('api/login/', TaggedTokenObtainPairView.as_view()),
    path('api/token/refresh/', TaggedTokenRefreshView.as_view()),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    path("api/", include("tenants.urls")),
    path("api/", include("complaints.urls")),
    path('api/', include('dashboard.urls')),
]
