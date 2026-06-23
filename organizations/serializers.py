from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from accounts.serializers import UserListSerializer
from organizations.models import Notice, Organization

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ('id', 'name', 'created_at')
        read_only_fields = ('id', 'created_at')


class AdminOrganizationListSerializer(OrganizationSerializer):
    owner_count = serializers.IntegerField(read_only=True)
    property_count = serializers.IntegerField(read_only=True)
    tenant_count = serializers.IntegerField(read_only=True)

    class Meta(OrganizationSerializer.Meta):
        fields = OrganizationSerializer.Meta.fields + (
            'owner_count',
            'property_count',
            'tenant_count',
        )


class AdminOrganizationDetailSerializer(AdminOrganizationListSerializer):
    owners = serializers.SerializerMethodField()

    class Meta(AdminOrganizationListSerializer.Meta):
        fields = AdminOrganizationListSerializer.Meta.fields + ('owners',)

    def get_owners(self, obj):
        owners = User.objects.filter(organization=obj, role='OWNER')
        return UserListSerializer(owners, many=True).data


class NoticeSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Notice
        fields = (
            'id',
            'organization',
            'created_by',
            'created_by_name',
            'title',
            'message',
            'is_active',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('organization', 'created_by', 'created_at', 'updated_at')

    def get_created_by_name(self, obj):
        if not obj.created_by_id:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username


class RegisterSerializer(serializers.Serializer):
    organization_name = serializers.CharField(max_length=255)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    phone_number = serializers.CharField(max_length=15)
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value

    @transaction.atomic
    def create(self, validated_data):
        organization = Organization.objects.create(
            name=validated_data['organization_name'],
        )
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone_number=validated_data['phone_number'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role='OWNER',
            organization=organization,
        )
        return user
