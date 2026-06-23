from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.permissions import ROLE_MANAGER, ROLE_OWNER, ROLE_TENANT
from accounts.utils import create_organization_user, validate_unique_user_identifiers
from organizations.models import Organization
from tenants.models import Tenant

from .models import User

UserModel = get_user_model()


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


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone_number')

    def validate_email(self, value):
        user = self.context['request'].user
        if User.objects.filter(email__iexact=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value


class UserListSerializer(serializers.ModelSerializer):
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
        )


class StaffUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'is_active')

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value


class CreateManagerSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    phone_number = serializers.CharField(max_length=15)
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        errors = validate_unique_user_identifiers(attrs['username'], attrs['email'])
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        organization = self.context['organization']
        return create_organization_user(
            organization=organization,
            role=ROLE_MANAGER,
            **validated_data,
        )


class CreateTenantAccountSerializer(serializers.Serializer):
    tenant_id = serializers.IntegerField()
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    phone_number = serializers.CharField(max_length=15, required=False, allow_blank=True)

    def validate(self, attrs):
        errors = validate_unique_user_identifiers(attrs['username'], attrs['email'])
        if errors:
            raise serializers.ValidationError(errors)

        organization = self.context['organization']
        try:
            tenant = Tenant.objects.get(
                pk=attrs['tenant_id'],
                organization=organization,
            )
        except Tenant.DoesNotExist:
            raise serializers.ValidationError({'tenant_id': 'Tenant not found in your organization.'})

        if tenant.user_id:
            raise serializers.ValidationError({'tenant_id': 'This tenant already has a login account.'})

        attrs['tenant'] = tenant
        if not attrs.get('phone_number'):
            attrs['phone_number'] = tenant.phone_number
        return attrs

    def create(self, validated_data):
        tenant = validated_data.pop('tenant')
        organization = self.context['organization']
        user = create_organization_user(
            organization=organization,
            role=ROLE_TENANT,
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone_number=validated_data['phone_number'],
        )
        tenant.user = user
        tenant.save(update_fields=['user', 'updated_at'])
        return user


class AdminCreateOwnerSerializer(serializers.Serializer):
    organization_id = serializers.IntegerField(required=False)
    organization_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    phone_number = serializers.CharField(max_length=15)
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        errors = validate_unique_user_identifiers(attrs['username'], attrs['email'])
        if errors:
            raise serializers.ValidationError(errors)

        organization_id = attrs.get('organization_id')
        organization_name = (attrs.get('organization_name') or '').strip()
        if organization_id is None and not organization_name:
            raise serializers.ValidationError(
                'Provide either organization_id or organization_name.'
            )
        if organization_id is not None:
            if not Organization.objects.filter(pk=organization_id).exists():
                raise serializers.ValidationError({'organization_id': 'Organization not found.'})
        return attrs

    def create(self, validated_data):
        organization_id = validated_data.pop('organization_id', None)
        organization_name = (validated_data.pop('organization_name', '') or '').strip()

        if organization_id is not None:
            organization = Organization.objects.get(pk=organization_id)
        else:
            organization = Organization.objects.create(name=organization_name)

        return create_organization_user(
            organization=organization,
            role=ROLE_OWNER,
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone_number=validated_data['phone_number'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'role', 'is_active', 'organization')

    def validate_role(self, value):
        if value == ROLE_TENANT:
            raise serializers.ValidationError('Use tenant account API to manage tenant users.')
        return value


class EmailOrUsernameTokenObtainPairSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'] = serializers.CharField(required=False, allow_blank=True)
        self.fields['email'] = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        login = (attrs.get('username') or attrs.get('email') or '').strip()
        password = attrs.get('password')

        if not login:
            raise serializers.ValidationError(
                'Must include either "username" or "email".'
            )
        if not password:
            raise serializers.ValidationError(
                {'password': 'This field is required.'}
            )

        user = self._get_user_by_login(login)
        if user is not None:
            attrs[self.username_field] = user.get_username()
        else:
            attrs[self.username_field] = login

        return super().validate(attrs)

    @staticmethod
    def _get_user_by_login(login):
        if '@' in login:
            return UserModel.objects.filter(
                email__iexact=login,
                is_active=True,
            ).first()
        return UserModel.objects.filter(
            username__iexact=login,
            is_active=True,
        ).first()
