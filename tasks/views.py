"""
TaskViewSet — thin HTTP adapter.

Responsibilities (views only):
  - Parse / validate request data via serializers
  - Delegate business logic to the service layer
  - Return appropriate HTTP responses

No business logic, no ORM queries, no domain rules here.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .filters import TaskFilter
from .permissions import IsOwner
from .serializers import TaskSerializer, TaskStatsSerializer
from . import services


class TaskViewSet(viewsets.ModelViewSet):
    """
    CRUD endpoint for Tasks.

    list:     GET  /api/tasks/               – filter, order, paginate
    create:   POST /api/tasks/               – auto-assigns to request.user
    retrieve: GET  /api/tasks/{id}/
    update:   PUT/PATCH /api/tasks/{id}/
    destroy:  DELETE /api/tasks/{id}/        – soft-delete, returns 204
    complete: POST /api/tasks/{id}/complete/ – marks status=DONE
    stats:    GET  /api/tasks/stats/         – counts grouped by status
    """

    serializer_class   = TaskSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    filterset_class    = TaskFilter
    ordering_fields    = ["created_at", "due_date", "priority"]
    ordering           = ["-created_at"]
    search_fields      = ["title", "description"]

    # ── Queryset ──────────────────────────────────────────────────────────────

    def get_queryset(self):
        """Delegate query scoping to the service layer."""
        return services.get_task_queryset(self.request.user, self.action)

    # ── Standard CRUD overrides ───────────────────────────────────────────────

    def perform_create(self, serializer):
        """
        Replace ModelViewSet's default save() with a service call so that
        owner assignment happens in the service, not in the serializer.
        """
        services.create_task(self.request.user, serializer.validated_data)

    def create(self, request, *args, **kwargs):
        """Validate → service → 201 with the created task body."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        # Re-fetch the saved instance so the response contains all DB-set fields.
        task = services.get_task_queryset(request.user, "list").latest("created_at")
        out = self.get_serializer(task)
        headers = self.get_success_headers(out.data)
        return Response(out.data, status=status.HTTP_201_CREATED, headers=headers)

    def destroy(self, request, *args, **kwargs):
        """Soft-delete via model; return 204 No Content."""
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ── Custom actions ────────────────────────────────────────────────────────

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        """POST /api/tasks/{id}/complete/ — marks status=DONE."""
        task = self.get_object()          # triggers IsOwner check automatically
        updated = services.complete_task(task)
        serializer = self.get_serializer(updated)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="stats")
    def stats(self, request):
        """GET /api/tasks/stats/ — task counts grouped by status."""
        counts = services.get_task_stats(request.user)
        serializer = TaskStatsSerializer(counts, many=True)
        return Response(serializer.data)
