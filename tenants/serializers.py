from rest_framework import serializers

from properties.models import Bed

from .models import Tenant


class BedLocationSerializer(serializers.Serializer):
    bed_number = serializers.CharField()
    bed_status = serializers.CharField()
    room_number = serializers.CharField()
    floor_number = serializers.IntegerField()
    property_id = serializers.IntegerField()
    property_name = serializers.CharField()


class TenantSerializer(serializers.ModelSerializer):
    bed_location = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Tenant
        fields = (
            'id',
            'organization',
            'user',
            'bed',
            'full_name',
            'phone_number',
            'email',
            'aadhaar_number',
            'emergency_contact_name',
            'emergency_contact_number',
            'joining_date',
            'leaving_date',
            'security_deposit',
            'monthly_rent',
            'status',
            'bed_location',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('organization', 'created_at', 'updated_at')

    def get_bed_location(self, obj):
        if not obj.bed_id:
            return None
        bed = obj.bed
        room = bed.room
        property_obj = room.property
        return {
            'bed_number': bed.bed_number,
            'bed_status': bed.status,
            'room_number': room.room_number,
            'floor_number': room.floor_number,
            'property_id': property_obj.id,
            'property_name': property_obj.name,
        }

    def validate_bed(self, bed):
        if bed is None:
            return bed
        request = self.context.get('request')
        organization = getattr(getattr(request, 'user', None), 'organization', None)
        if organization and bed.room.property.organization_id != organization.id:
            raise serializers.ValidationError(
                'Bed must belong to your organization.'
            )
        if bed.status == 'OCCUPIED':
            existing = Tenant.objects.filter(bed=bed, status='ACTIVE')
            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise serializers.ValidationError('Bed is already occupied.')
        return bed


class AssignBedSerializer(serializers.Serializer):
    bed_id = serializers.PrimaryKeyRelatedField(queryset=Bed.objects.all())

    def validate_bed_id(self, bed):
        request = self.context.get('request')
        organization = getattr(getattr(request, 'user', None), 'organization', None)
        if organization and bed.room.property.organization_id != organization.id:
            raise serializers.ValidationError(
                'Bed must belong to your organization.'
            )
        if bed.status == 'OCCUPIED':
            raise serializers.ValidationError('Bed is already occupied.')
        return bed


class CheckoutSerializer(serializers.Serializer):
    leaving_date = serializers.DateField(required=False)
