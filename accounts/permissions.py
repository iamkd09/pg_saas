from rest_framework.permissions import BasePermission

ROLE_SUPER_ADMIN = 'SUPER_ADMIN'
ROLE_OWNER = 'OWNER'
ROLE_MANAGER = 'MANAGER'
ROLE_TENANT = 'TENANT'

ALL_ROLES = (ROLE_SUPER_ADMIN, ROLE_OWNER, ROLE_MANAGER, ROLE_TENANT)


def is_super_admin(user):
    return user.is_authenticated and (
        user.is_superuser or getattr(user, 'role', None) == ROLE_SUPER_ADMIN
    )


class RolePermission(BasePermission):
    """Allow access when the user's role is in allowed_roles. SUPER_ADMIN always passes."""

    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_super_admin(user):
            return True
        return getattr(user, 'role', None) in self.allowed_roles


def require_roles(*roles):
    """Factory for view-level role checks. Usage: permission_classes = [IsAuthenticated, require_roles('OWNER', 'MANAGER')]"""

    class _RolePermission(RolePermission):
        allowed_roles = roles

    return _RolePermission


class IsSuperAdmin(RolePermission):
    allowed_roles = (ROLE_SUPER_ADMIN,)


class IsOwnerOrAbove(RolePermission):
    allowed_roles = (ROLE_OWNER,)


class IsManagerOrAbove(RolePermission):
    allowed_roles = (ROLE_OWNER, ROLE_MANAGER)


class IsTenantOrAbove(RolePermission):
    allowed_roles = (ROLE_OWNER, ROLE_MANAGER, ROLE_TENANT)
