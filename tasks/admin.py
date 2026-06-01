from django.contrib import admin
from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display    = ["title", "status", "priority", "assigned_to", "due_date", "is_deleted", "created_at"]
    list_filter     = ["status", "priority", "is_deleted"]
    search_fields   = ["title", "description"]
    readonly_fields = ["id", "created_at", "updated_at"]
    actions         = ["hard_delete_selected"]

    def get_queryset(self, request):
        """Show all tasks in admin, including soft-deleted ones."""
        return Task.all_objects.all()

    @admin.action(description="Permanently delete selected tasks")
    def hard_delete_selected(self, request, queryset):
        """Hard-delete: bypass soft-delete for data-retention / admin cleanup."""
        count = queryset.count()
        for task in queryset:
            task.hard_delete()
        self.message_user(request, f"{count} task(s) permanently deleted.")
