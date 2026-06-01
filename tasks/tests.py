"""
Task API Test Suite — 5 required test cases + 5 bonus cases.

Covers:
  1. Create task (authenticated)                       → 201
  2. List tasks with status filter                     → filtered results
  3. Mark task complete via custom action              → status=DONE
  4. Unauthenticated request returns 401
  5. User cannot delete another user's task            → 403
  6. (Bonus) Stats endpoint returns aggregated counts
  7. (Bonus) User cannot edit another user's task      → 403
  8. (Bonus) User cannot complete another user's task  → 403
  9. (Bonus) Create task with past due_date            → 400
  10. (Bonus) Soft-delete hides task from list but keeps DB row
"""

from datetime import date, timedelta

from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tasks.models import Task


# ── Helpers ──────────────────────────────────────────────────────────────────

def get_jwt_token(user):
    """Generate a JWT access token for the given user."""
    return str(RefreshToken.for_user(user).access_token)


def auth_client(user):
    """Return an APIClient authenticated as the given user."""
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {get_jwt_token(user)}")
    return client


# ── Test Cases ────────────────────────────────────────────────────────────────

class TaskAPITests(TestCase):
    """Core test suite for the Task API."""

    TASKS_URL    = "/api/tasks/"
    TASK_URL     = lambda self, pk: f"/api/tasks/{pk}/"
    COMPLETE_URL = lambda self, pk: f"/api/tasks/{pk}/complete/"
    STATS_URL    = "/api/tasks/stats/"

    def setUp(self):
        # Two independent users
        self.user1 = User.objects.create_user(username="alice", password="pass1234")
        self.user2 = User.objects.create_user(username="bob",   password="pass1234")

        # Pre-existing task owned by user1
        self.task1 = Task.objects.create(
            title="Alice's Task",
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
            assigned_to=self.user1,
        )
        # Pre-existing task owned by user2
        self.task2 = Task.objects.create(
            title="Bob's Task",
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.LOW,
            assigned_to=self.user2,
        )

        # Authenticated clients
        self.client1 = auth_client(self.user1)
        self.client2 = auth_client(self.user2)

    # ── Test 1: Create task (authenticated) ──────────────────────────────────

    def test_create_task_authenticated(self):
        """Authenticated user can create a task — returns 201 with task data."""
        payload = {
            "title": "New Task",
            "description": "A description",
            "priority": "HIGH",
        }
        response = self.client1.post(self.TASKS_URL, payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["title"], "New Task")
        self.assertEqual(response.data["status"], "TODO")
        self.assertEqual(response.data["assigned_to"], self.user1.pk)

    # ── Test 2: List tasks with status filter ────────────────────────────────

    def test_list_tasks_with_status_filter(self):
        """GET /api/tasks/?status=TODO returns only TODO tasks owned by the user."""
        Task.objects.create(
            title="Done Task",
            status=Task.Status.DONE,
            assigned_to=self.user1,
        )

        response = self.client1.get(self.TASKS_URL, {"status": "TODO"})

        self.assertEqual(response.status_code, 200)
        results = response.data["results"]
        self.assertTrue(all(t["status"] == "TODO" for t in results))
        titles = [t["title"] for t in results]
        self.assertIn("Alice's Task", titles)
        self.assertNotIn("Done Task", titles)
        self.assertNotIn("Bob's Task", titles)

    # ── Test 3: Mark task complete via custom action ──────────────────────────

    def test_complete_action_marks_task_done(self):
        """POST /api/tasks/{id}/complete/ sets status to DONE and returns 200."""
        response = self.client1.post(self.COMPLETE_URL(self.task1.pk))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "DONE")

        self.task1.refresh_from_db()
        self.assertEqual(self.task1.status, Task.Status.DONE)

    # ── Test 4: Unauthenticated request returns 401 ──────────────────────────

    def test_unauthenticated_request_returns_401(self):
        """No JWT token → 401 Unauthorized for list, create, and detail endpoints."""
        anon = APIClient()

        self.assertEqual(anon.get(self.TASKS_URL).status_code, 401)
        self.assertEqual(anon.post(self.TASKS_URL, {"title": "x"}).status_code, 401)
        self.assertEqual(anon.get(self.TASK_URL(self.task1.pk)).status_code, 401)
        self.assertEqual(anon.post(self.COMPLETE_URL(self.task1.pk)).status_code, 401)

    # ── Test 5: User cannot delete another user's task → 403 ─────────────────

    def test_user_cannot_delete_another_users_task(self):
        """User2 attempting to DELETE user1's task must receive 403 Forbidden."""
        response = self.client2.delete(self.TASK_URL(self.task1.pk))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Task.objects.filter(pk=self.task1.pk).exists())

    # ── Bonus Test 6: User cannot edit another user's task → 403 ─────────────

    def test_user_cannot_edit_another_users_task(self):
        """User2 attempting to PATCH user1's task must receive 403 Forbidden."""
        response = self.client2.patch(
            self.TASK_URL(self.task1.pk),
            {"title": "Hacked"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    # ── Bonus Test 7: Stats endpoint returns aggregated counts ────────────────

    def test_stats_endpoint_returns_counts_by_status(self):
        """GET /api/tasks/stats/ returns task counts grouped by status."""
        Task.objects.create(
            title="Done for Stats",
            status=Task.Status.DONE,
            assigned_to=self.user1,
        )

        response = self.client1.get(self.STATS_URL)

        self.assertEqual(response.status_code, 200)
        stats = {item["status"]: item["count"] for item in response.data}
        self.assertEqual(stats.get("TODO"), 1)
        self.assertEqual(stats.get("DONE"), 1)

    # ── Bonus Test 8: User cannot complete another user's task → 403 ──────────

    def test_user_cannot_complete_another_users_task(self):
        """User2 POSTing to /complete/ on user1's task must receive 403 Forbidden."""
        response = self.client2.post(self.COMPLETE_URL(self.task1.pk))
        self.assertEqual(response.status_code, 403)
        # Verify the task was NOT marked done
        self.task1.refresh_from_db()
        self.assertNotEqual(self.task1.status, Task.Status.DONE)

    # ── Bonus Test 9: Past due_date is rejected on create → 400 ──────────────

    def test_create_task_rejects_past_due_date(self):
        """POST with a due_date in the past must return 400 Bad Request."""
        payload = {
            "title": "Overdue Task",
            "due_date": str(date.today() - timedelta(days=1)),
        }
        response = self.client1.post(self.TASKS_URL, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("due_date", response.data)

    # ── Bonus Test 10: Soft-delete ────────────────────────────────────────────

    def test_soft_delete_hides_task_from_list_but_keeps_db_row(self):
        """
        DELETE /api/tasks/{id}/ must:
          - Return 204
          - Hide the task from subsequent GET /api/tasks/
          - Keep the database row with is_deleted=True
        """
        from tasks.models import Task as TaskModel

        response = self.client1.delete(self.TASK_URL(self.task1.pk))
        self.assertEqual(response.status_code, 204)

        # Task no longer appears in the list
        list_response = self.client1.get(self.TASKS_URL)
        ids_in_list = [t["id"] for t in list_response.data["results"]]
        self.assertNotIn(str(self.task1.pk), ids_in_list)

        # Row still exists in the DB with is_deleted=True
        db_task = TaskModel.all_objects.get(pk=self.task1.pk)
        self.assertTrue(db_task.is_deleted)
