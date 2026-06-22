from rest_framework.exceptions import PermissionDenied


class OrganizationScopedMixin:
    """Scope queryset and creates to the authenticated user's organization."""

    organization_field = 'organization'

    def _is_super_admin(self):
        user = self.request.user
        return user.is_superuser or getattr(user, 'role', None) == 'SUPER_ADMIN'

    def get_queryset(self):
        queryset = super().get_queryset()
        if self._is_super_admin():
            return queryset
        organization = getattr(self.request.user, 'organization', None)
        if organization is None:
            return queryset.none()
        return queryset.filter(**{self.organization_field: organization})

    def perform_create(self, serializer):
        organization = getattr(self.request.user, 'organization', None)
        if organization is None:
            raise PermissionDenied('User is not assigned to an organization.')
        serializer.save(**{self.organization_field: organization})
