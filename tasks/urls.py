"""
URL routing for the tasks app.
Uses DRF's DefaultRouter to auto-generate all CRUD + custom action URLs.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TaskViewSet

router = DefaultRouter()
router.register(r"tasks", TaskViewSet, basename="task")

urlpatterns = [
    path("", include(router.urls)),
]
