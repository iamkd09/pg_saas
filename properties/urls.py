from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import BedViewSet, PropertyViewSet, RoomViewSet, VacantBedViewSet

router = DefaultRouter()
router.register(r'properties', PropertyViewSet)
router.register(r'beds/vacant', VacantBedViewSet, basename='vacant-beds')

room_list = RoomViewSet.as_view({'get': 'list', 'post': 'create'})
room_detail = RoomViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy',
})
bed_list = BedViewSet.as_view({'get': 'list', 'post': 'create'})
bed_detail = BedViewSet.as_view({
    'get': 'retrieve',
    'patch': 'partial_update',
    'delete': 'destroy',
})

urlpatterns = router.urls + [
    path(
        'properties/<int:property_pk>/rooms/',
        room_list,
        name='property-rooms-list',
    ),
    path(
        'properties/<int:property_pk>/rooms/<int:pk>/',
        room_detail,
        name='property-rooms-detail',
    ),
    path(
        'rooms/<int:room_pk>/beds/',
        bed_list,
        name='room-beds-list',
    ),
    path(
        'rooms/<int:room_pk>/beds/<int:pk>/',
        bed_detail,
        name='room-beds-detail',
    ),
]
