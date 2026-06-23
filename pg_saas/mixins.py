from accounts.permissions import ROLE_TENANT, is_super_admin
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied


class OrganizationFilterMixin:
    organization_field = 'organization'

    def _is_super_admin(self):
        return is_super_admin(self.request.user)

    def _get_user_organization(self):
        return getattr(self.request.user, 'organization', None)

    def filter_queryset_by_organization(self, queryset):
        if self._is_super_admin():
            return queryset
        organization = self._get_user_organization()
        if organization is None:
            return queryset.none()
        return queryset.filter(**{self.organization_field: organization})

    def get_organization_for_create(self):
        if self._is_super_admin():
            organization = self.request.data.get('organization')
            if organization is None:
                raise PermissionDenied('Super admin must specify an organization.')
            return organization
        organization = self._get_user_organization()
        if organization is None:
            raise PermissionDenied('User is not assigned to an organization.')
        return organization


class OrganizationScopedMixin(OrganizationFilterMixin):
    """Scope queryset and creates to the authenticated user's organization."""

    def get_queryset(self):
        queryset = super().get_queryset()
        return self.filter_queryset_by_organization(queryset)

    def perform_create(self, serializer):
        organization = self.get_organization_for_create()
        serializer.save(**{self.organization_field: organization})


class PropertyNestedMixin(OrganizationFilterMixin):
    """Ensure nested resources belong to a property in the user's organization."""

    def get_property(self):
        from properties.models import Property

        queryset = Property.objects.all()
        if not self._is_super_admin():
            organization = self._get_user_organization()
            if organization is None:
                raise PermissionDenied('User is not assigned to an organization.')
            queryset = queryset.filter(organization=organization)
        return get_object_or_404(queryset, pk=self.kwargs['property_pk'])

    def get_room(self):
        from properties.models import Room

        queryset = Room.objects.select_related('property')
        if not self._is_super_admin():
            organization = self._get_user_organization()
            if organization is None:
                raise PermissionDenied('User is not assigned to an organization.')
            queryset = queryset.filter(property__organization=organization)
        return get_object_or_404(queryset, pk=self.kwargs['room_pk'])


class TenantSelfAccessMixin:
    """Limit TENANT role users to their own tenant record."""

    def filter_for_tenant_role(self, queryset):
        from dashboard.services import get_tenant_for_user

        user = self.request.user
        if is_super_admin(user) or getattr(user, 'role', None) != ROLE_TENANT:
            return queryset
        tenant = get_tenant_for_user(user)
        if tenant is None:
            return queryset.none()
        return queryset.filter(pk=tenant.pk)
