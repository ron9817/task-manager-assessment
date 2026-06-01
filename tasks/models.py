"""
Task model with UUID primary key, status/priority choices,
indexed fields, FK to the auth User, and soft-delete support.
"""

import uuid
from django.db import models
from django.contrib.auth.models import User


class SoftDeleteManager(models.Manager):
    """Default manager — transparently excludes soft-deleted tasks."""
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class AllObjectsManager(models.Manager):
    """Unfiltered manager — includes soft-deleted tasks (for admin / auditing)."""
    def get_queryset(self):
        return super().get_queryset()



class Task(models.Model):

    class Status(models.TextChoices):
        TODO        = "TODO",        "To Do"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        DONE        = "DONE",        "Done"

    class Priority(models.TextChoices):
        LOW    = "LOW",    "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH   = "HIGH",   "High"

    # ── Fields ──────────────────────────────────────────────────────────
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title       = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    status      = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        db_index=True,          # fast filter by status
    )
    priority    = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    due_date    = models.DateField(null=True, blank=True, db_index=True)  # fast filter by date
    assigned_to = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tasks",
    )
    is_deleted  = models.BooleanField(default=False, db_index=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    objects     = SoftDeleteManager()   # default: active tasks only
    all_objects = AllObjectsManager()   # unfiltered: includes deleted


    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"], name="task_status_priority_idx"),
        ]

    def __str__(self):
        return f"[{self.priority}] {self.title} ({self.status})"

    # ── Business logic ──────────────────────────────────────────

    def mark_complete(self):
        """Set status to DONE (business logic lives on the model)."""
        self.status = self.Status.DONE
        self.save(update_fields=["status", "updated_at"])

    def delete(self, using=None, keep_parents=False):
        """Soft-delete: mark the row as deleted instead of removing it."""
        self.is_deleted = True
        self.save(update_fields=["is_deleted", "updated_at"])

    def hard_delete(self, using=None, keep_parents=False):
        """Permanently remove the row from the database (admin / data-retention use)."""
        super().delete(using=using, keep_parents=keep_parents)
