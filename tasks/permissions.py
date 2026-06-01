"""
Custom permission: only the task owner (assigned_to) can modify their task.
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwner(BasePermission):
    """
    Object-level permission: allows access only if the requesting user
    is the task's assigned_to user.

    Read-safe methods (GET, HEAD, OPTIONS) are allowed for any
    authenticated user who can see the task (scoped by get_queryset).
    Write methods (PUT, PATCH, DELETE) require ownership.
    """

    message = "You do not have permission to modify another user's task."

    def has_object_permission(self, request, view, obj):
        # Ownership check applies to all methods.
        # Safe-method data scoping is handled upstream by get_queryset().
        return obj.assigned_to == request.user
