from rest_framework import serializers

from organizations.models import Organization

from .models import User


class OrganizationSummarySerializer(serializers.ModelSerializer):

    class Meta:
        model = Organization
        fields = ('id', 'name', 'created_at')


class UserProfileSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'role',
            'organization',
            'is_active',
            'date_joined',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields
