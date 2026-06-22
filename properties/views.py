from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from pg_saas.mixins import OrganizationScopedMixin

from .models import Property
from .serializers import PropertySerializer


@extend_schema_view(
    list=extend_schema(
        summary='List properties',
        description='Returns properties belonging to the authenticated user\'s organization.',
    ),
    create=extend_schema(
        summary='Create a property',
        description='Creates a property under the authenticated user\'s organization.',
    ),
    retrieve=extend_schema(summary='Retrieve a property'),
    update=extend_schema(summary='Update a property'),
    partial_update=extend_schema(summary='Partially update a property'),
    destroy=extend_schema(summary='Delete a property'),
)
@extend_schema(tags=['Properties'])
class PropertyViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = Property.objects.all()
    serializer_class = PropertySerializer
