"""Konfiguracja gunicorna, wczytywana automatycznie z katalogu projektu.

Przed startem workerów przygotowuje bazę: migracje, oferta i dane demo
(tylko gdy baza jest pusta) oraz pliki statyczne. Dzięki temu serwis działa
nawet wtedy, gdy na Renderze jako Build Command ustawiono samo
`pip install -r requirements.txt` zamiast `./build.sh`, a także po restarcie
darmowej instancji, która nie ma trwałego dysku.
"""
import os


def on_starting(server):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "drzwi3d.settings")
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connections

    from konfigurator.models import ModelDrzwi

    call_command("migrate", interactive=False, verbosity=0)
    if not ModelDrzwi.objects.exists():
        server.log.info("Pusta baza: wczytuję ofertę i dane demo")
        call_command("zaladuj_oferte")
        call_command("utworz_demo_admina")
        call_command("generuj_dane_demo")
        if os.environ.get("DJANGO_SUPERUSER_USERNAME") and os.environ.get("DJANGO_SUPERUSER_PASSWORD"):
            try:
                call_command("createsuperuser", interactive=False)
            except Exception as blad:  # konto już istnieje itp.
                server.log.warning("Nie utworzono konta admina: %s", blad)
    if not settings.DEBUG and not (settings.STATIC_ROOT / "admin").exists():
        call_command("collectstatic", interactive=False, verbosity=0)
    connections.close_all()  # workery otwierają własne połączenia po fork()
