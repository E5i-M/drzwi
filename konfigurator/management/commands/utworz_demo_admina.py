from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand

NAZWA = "admin"
HASLO = "demoadmin"


class Command(BaseCommand):
    help = "Tworzy publiczne konto demo do panelu admina (tylko podgląd, bez edycji)."

    def handle(self, *args, **opts):
        User = get_user_model()
        uzytkownik, _ = User.objects.get_or_create(username=NAZWA)
        uzytkownik.set_password(HASLO)
        uzytkownik.is_staff = True
        uzytkownik.is_superuser = False
        uzytkownik.save()

        # Tylko uprawnienia "view" dla modeli konfiguratora
        uzytkownik.user_permissions.set(
            Permission.objects.filter(content_type__app_label="konfigurator", codename__startswith="view_")
        )
        self.stdout.write(self.style.SUCCESS(f"Konto demo gotowe: {NAZWA} / {HASLO} (tylko podgląd)."))
