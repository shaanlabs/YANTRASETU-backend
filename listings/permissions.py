from rest_framework import permissions

class IsProvider(permissions.BasePermission):
    """Allows access only to providers."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_provider)

class IsOperator(permissions.BasePermission):
    """Allows access only to operators."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_operator)

class IsSeeker(permissions.BasePermission):
    """Allows access only to seekers."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_seeker)

class IsPartner(permissions.BasePermission):
    """Allows access only to partners."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_partner)

class IsOwnerOrReadOnly(permissions.BasePermission):
    """Object-level permission to only allow owners of an object to edit it."""
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        # For MachineListing, Inquiry, etc.
        if hasattr(obj, 'provider'):
            return obj.provider == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'sender'):
            return obj.sender == request.user
        return False
