"""
Task serializers — responsible for validation and representation only.

Design decisions:
  - validate_due_date: date-boundary validation is an input constraint,
    not a business rule, so it stays here.
  - Owner assignment has been moved to TaskService.create_task() so that
    no serializer method needs access to request.user.
  - TaskStatsSerializer handles the bonus stats shape.
"""

from django.utils import timezone
from rest_framework import serializers

from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    # Show username instead of raw FK id in read responses
    assigned_to_username = serializers.CharField(
        source="assigned_to.username", read_only=True
    )

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "status",
            "priority",
            "due_date",
            "assigned_to",
            "assigned_to_username",
            "is_deleted",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "assigned_to",
            "assigned_to_username",
            "is_deleted",
        ]

    def validate_due_date(self, value):
        """Reject a due_date in the past on create — this is input validation."""
        if value and self.context["request"].method == "POST":
            if value < timezone.now().date():
                raise serializers.ValidationError("due_date cannot be in the past.")
        return value

    # NOTE: create() is intentionally omitted here.
    # Owner assignment (assigned_to = request.user) is performed by
    # TaskService.create_task() so that serializers remain request-agnostic.


class TaskStatsSerializer(serializers.Serializer):
    """Used by the bonus stats endpoint."""
    status = serializers.CharField()
    count  = serializers.IntegerField()
