"""Role-based access control. Roles are checked on the server for every request (SR-AC-01)."""

from rest_framework.permissions import BasePermission

from .models import Role


def roles_required(*roles):
    allowed = frozenset(roles)

    class _HasRole(BasePermission):
        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.is_active and user.role in allowed)

    _HasRole.allowed_roles = allowed
    return _HasRole


IsAdmin = roles_required(Role.ADMIN)
IsAnalystOrAdmin = roles_required(Role.ADMIN, Role.ANALYST)
IsAnyRole = roles_required(Role.ADMIN, Role.ANALYST, Role.VIEWER)
