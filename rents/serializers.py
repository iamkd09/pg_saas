from decimal import Decimal

from rest_framework import serializers

from .models import Rent


class RentSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.full_name', read_only=True)
    property_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Rent
        fields = (
            'id',
            'tenant',
            'tenant_name',
            'property_name',
            'rent_month',
            'amount',
            'due_date',
            'paid_date',
            'late_fee',
            'amount_paid',
            'status',
            'remarks',
            'created_at',
        )
        read_only_fields = ('created_at',)

    def get_property_name(self, obj):
        if not obj.tenant.bed_id:
            return None
        return obj.tenant.bed.room.property.name

    def validate_tenant(self, tenant):
        request = self.context.get('request')
        organization = getattr(getattr(request, 'user', None), 'organization', None)
        if organization and tenant.organization_id != organization.id:
            raise serializers.ValidationError(
                'Tenant must belong to your organization.'
            )
        return tenant


class GenerateMonthlyRentSerializer(serializers.Serializer):
    rent_month = serializers.DateField(help_text='Use first day of month')
    due_date = serializers.DateField()


class RecordPaymentSerializer(serializers.Serializer):
    amount_paid = serializers.DecimalField(max_digits=10, decimal_places=2)
    paid_date = serializers.DateField(required=False)
    remarks = serializers.CharField(required=False, allow_blank=True)

    def validate_amount_paid(self, value):
        if value <= Decimal('0'):
            raise serializers.ValidationError('Payment amount must be greater than zero.')
        return value
