from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsManagerOrAbove, is_super_admin
from pg_saas.mixins import OrganizationScopedMixin, PropertyNestedMixin

from .models import Bed, Property, Room
from .serializers import (
    BedSerializer,
    PropertySerializer,
    RoomSerializer,
    RoomWriteSerializer,
)


def _annotate_property_stats(queryset):
    return queryset.annotate(
        room_count=Count('rooms', distinct=True),
        total_beds=Count('rooms__beds', distinct=True),
        vacant_beds=Count(
            'rooms__beds',
            filter=Q(rooms__beds__status='VACANT'),
            distinct=True,
        ),
    )


def _annotate_room_stats(queryset):
    return queryset.annotate(
        bed_count=Count('beds', distinct=True),
        vacant_bed_count=Count(
            'beds',
            filter=Q(beds__status='VACANT'),
            distinct=True,
        ),
    ).prefetch_related('beds')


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

    def get_queryset(self):
        return _annotate_property_stats(super().get_queryset())


@extend_schema(tags=['Properties'])
class RoomViewSet(PropertyNestedMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsManagerOrAbove]

    def get_queryset(self):
        return _annotate_room_stats(
            Room.objects.filter(property_id=self.kwargs['property_pk'])
        )

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return RoomWriteSerializer
        return RoomSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['property'] = self.get_property()
        return context

    def perform_create(self, serializer):
        serializer.save(property=self.get_property())

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        output = RoomSerializer(
            _annotate_room_stats(Room.objects.filter(pk=serializer.instance.pk)).first(),
            context=self.get_serializer_context(),
        )
        return Response(output.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        output = RoomSerializer(
            _annotate_room_stats(Room.objects.filter(pk=instance.pk)).first(),
            context=self.get_serializer_context(),
        )
        return Response(output.data)


@extend_schema(tags=['Properties'])
class BedViewSet(PropertyNestedMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsManagerOrAbove]
    serializer_class = BedSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        queryset = Bed.objects.filter(room_id=self.kwargs['room_pk'])
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())
        return queryset

    def perform_create(self, serializer):
        serializer.save(room=self.get_room())

    def destroy(self, request, *args, **kwargs):
        bed = self.get_object()
        if bed.status == 'OCCUPIED':
            return Response(
                {'detail': 'Cannot delete an occupied bed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


@extend_schema(tags=['Properties'])
class VacantBedViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsManagerOrAbove]
    serializer_class = BedSerializer

    def get_queryset(self):
        queryset = Bed.objects.filter(status='VACANT').select_related(
            'room',
            'room__property',
        )
        if not is_super_admin(self.request.user):
            organization = getattr(self.request.user, 'organization', None)
            if organization is None:
                return Bed.objects.none()
            queryset = queryset.filter(room__property__organization=organization)

        property_id = self.request.query_params.get('property')
        if property_id:
            queryset = queryset.filter(room__property_id=property_id)
        return queryset
