from rest_framework import serializers

from .models import Complaint


class ComplaintSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.full_name', read_only=True)

    class Meta:
        model = Complaint
        fields = (
            'id',
            'tenant',
            'tenant_name',
            'title',
            'description',
            'status',
            'created_at',
        )
        read_only_fields = ('created_at',)

    def validate_tenant(self, tenant):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if user and getattr(user, 'role', None) == 'TENANT':
            from dashboard.services import get_tenant_for_user

            linked_tenant = get_tenant_for_user(user)
            if linked_tenant is None or linked_tenant.pk != tenant.pk:
                raise serializers.ValidationError(
                    'You can only create complaints for your own profile.'
                )
        elif user and getattr(user, 'organization', None):
            if tenant.organization_id != user.organization_id:
                raise serializers.ValidationError(
                    'Tenant must belong to your organization.'
                )
        return tenant
