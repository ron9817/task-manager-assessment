#!/bin/sh
set -e

# ─────────────────────────────────────────────────────────────
# Entrypoint for Task Manager API
# Runs migrations, optionally creates a superuser, then starts gunicorn.
#
# Superuser env vars (set in docker-compose.yml or pass on CLI):
#   DJANGO_SUPERUSER_USERNAME  (default: admin)
#   DJANGO_SUPERUSER_EMAIL     (default: admin@example.com)
#   DJANGO_SUPERUSER_PASSWORD  (default: adminpass123)
# ─────────────────────────────────────────────────────────────

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║       Task Manager API — Starting        ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Step 1: Migrations ──────────────────────────────────────
echo "▶ Running database migrations..."
python manage.py migrate --noinput
echo "✅ Migrations complete."
echo ""

# ── Step 2: Static files ────────────────────────────────────
echo "▶ Collecting static files..."
python manage.py collectstatic --noinput -v 0
echo "✅ Static files collected."
echo ""

# ── Step 3: Superuser creation (idempotent) ─────────────────
echo "▶ Checking superuser..."

python manage.py shell << 'PYEOF'
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin")
email    = os.environ.get("DJANGO_SUPERUSER_EMAIL",    "admin@example.com")
password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "adminpass123")

if User.objects.filter(username=username).exists():
    print(f"ℹ️  Superuser already exists — skipping creation.")
    print(f"   Username : {username}")
else:
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"✅ Superuser created successfully!")
    print(f"   Username : {username}")
    print(f"   Email    : {email}")
    print(f"   Password : {password}")
    print(f"   Admin UI : http://localhost:8000/admin/")
PYEOF

echo ""

# ── Step 4: Start Gunicorn ───────────────────────────────────
echo "▶ Starting Gunicorn on 0.0.0.0:8000 ..."
echo "   Use the superuser credentials above to log in via the Swagger UI and Try out the application."
echo "   Swagger UI : http://localhost:8000/api/docs/"
echo "══════════════════════════════════════════"
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --timeout 60 \
    --access-logfile - \
    --error-logfile -
