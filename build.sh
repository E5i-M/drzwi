#!/usr/bin/env bash
# Skrypt budowania na Render
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate
python manage.py zaladuj_oferte
python manage.py utworz_demo_admina
python manage.py generuj_dane_demo   # przykładowe statystyki do dashboardu (usuń w produkcji)

# Twoje pełne konto admina z DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD (jeśli ustawione)
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
    python manage.py createsuperuser --no-input || true
fi
