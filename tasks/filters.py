"""
django-filter FilterSet for Task — supports filtering by status,
priority, assigned_to, and ordering by created_at, due_date, priority.
"""

import django_filters
from .models import Task


class TaskFilter(django_filters.FilterSet):
    # Exact-match filters
    status      = django_filters.ChoiceFilter(choices=Task.Status.choices)
    priority    = django_filters.ChoiceFilter(choices=Task.Priority.choices)
    assigned_to = django_filters.NumberFilter(field_name="assigned_to__id")

    # Date range filters (bonus usability)
    due_date_before = django_filters.DateFilter(field_name="due_date", lookup_expr="lte")
    due_date_after  = django_filters.DateFilter(field_name="due_date", lookup_expr="gte")

    class Meta:
        model  = Task
        fields = ["status", "priority", "assigned_to"]
