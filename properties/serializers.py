from rest_framework import serializers

from .models import Bed, Property, Room


class PropertySerializer(serializers.ModelSerializer):
    room_count = serializers.IntegerField(read_only=True)
    total_beds = serializers.IntegerField(read_only=True)
    vacant_beds = serializers.IntegerField(read_only=True)

    class Meta:
        model = Property
        fields = (
            'id',
            'organization',
            'name',
            'address',
            'total_floors',
            'room_count',
            'total_beds',
            'vacant_beds',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('organization', 'created_at', 'updated_at')


class BedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bed
        fields = ('id', 'room', 'bed_number', 'status', 'created_at')
        read_only_fields = ('room', 'created_at')


class RoomSerializer(serializers.ModelSerializer):
    beds = BedSerializer(many=True, read_only=True)
    bed_count = serializers.IntegerField(read_only=True)
    vacant_bed_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Room
        fields = (
            'id',
            'property',
            'room_number',
            'floor_number',
            'rent_amount',
            'capacity',
            'bed_count',
            'vacant_bed_count',
            'beds',
            'created_at',
        )
        read_only_fields = ('property', 'created_at')


class RoomWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ('room_number', 'floor_number', 'rent_amount', 'capacity')
