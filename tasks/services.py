"""
Task service layer — all business logic lives here, not in views or serializers.

Responsibilities:
  - Query scoping per user / action
  - Task creation with owner assignment
  - Marking a task complete
  - Aggregating task stats

Views call services; services call models. No HTTP concepts here.
"""

from django.db.models import Count

from .models import Task


# ── Query helpers ────────────────────────────────────────────────────────────

def get_task_queryset(user, action: str):
    """
    Return the appropriate Task queryset for the given (user, action).

    - list / create / stats → only the requesting user's own tasks
    - detail / update / delete → all tasks (so IsOwner can fire a 403
      instead of silently returning a 404)
    """
    qs = Task.objects.select_related("assigned_to")
    if action in ("list", "create", "stats"):
        return qs.filter(assigned_to=user)
    return qs


# ── Mutation helpers ─────────────────────────────────────────────────────────

def create_task(user, validated_data: dict) -> Task:
    """
    Create and persist a new Task, assigning it to *user*.

    The caller (serializer) must have already run full validation;
    this function only adds the owner and delegates to the ORM.
    """
    validated_data["assigned_to"] = user
    return Task.objects.create(**validated_data)


def complete_task(task: Task) -> Task:
    """
    Mark *task* as DONE and persist the change.

    Delegates to the model method so the status-transition rule
    (DONE state) is defined in exactly one place.
    """
    task.mark_complete()
    return task


# ── Read-only aggregations ───────────────────────────────────────────────────

def get_task_stats(user):
    """
    Return a queryset of dicts: [{'status': ..., 'count': ...}, ...]
    scoped to *user*'s tasks — executed as a single DB aggregation query.
    """
    return (
        Task.objects
        .filter(assigned_to=user)
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )
