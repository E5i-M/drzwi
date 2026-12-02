"""Ustawienia projektu drzwi3d (konfigurator drzwi 3D)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Render ustawia zmienną RENDER: tam domyślnie wyłączamy tryb debug
NA_RENDERZE = bool(os.environ.get("RENDER"))


def _klucz_tajny():
    if klucz := os.environ.get("DJANGO_SECRET_KEY"):
        return klucz
    if not NA_RENDERZE:
        return "dev-tylko-lokalnie-zmien-to-w-produkcji"
    # Brak klucza na serwerze: losujemy raz i trzymamy w pliku (do następnego wdrożenia)
    import secrets
    plik = BASE_DIR / ".klucz_tajny"
    if not plik.exists():
        plik.write_text(secrets.token_urlsafe(50))
    return plik.read_text().strip()


SECRET_KEY = _klucz_tajny()
DEBUG = os.environ.get("DJANGO_DEBUG", "0" if NA_RENDERZE else "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = []

# Render podaje adres serwisu w tej zmiennej
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "konfigurator",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "konfigurator.analityka.AnalitykaMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "drzwi3d.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "konfigurator.context_processors.marka",
            ],
        },
    },
]

WSGI_APPLICATION = "drzwi3d.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pl"
TIME_ZONE = "Europe/Warsaw"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# WhiteNoise serwuje pliki także prosto z katalogów aplikacji, więc strona ma style i 3D
# nawet wtedy, gdy collectstatic nie zostało uruchomione (np. inny Build Command na Renderze)
WHITENOISE_USE_FINDERS = True
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
SERWUJ_MEDIA = os.environ.get("DJANGO_SERWUJ_MEDIA", "1" if NA_RENDERZE else "0") == "1"

# Zrzut podglądu 3D dołączany do zapytania (base64 PNG/JPEG)
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
MAKS_ROZMIAR_ZRZUTU = 3 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Marka ---------------------------------------------------------------
# Producent, którego "udaje" demo, oraz studio, które je zbudowało.
PRODUCENT_NAZWA = os.environ.get("PRODUCENT_NAZWA", "Drzwi Demo")
WYKONAWCA_NAZWA = os.environ.get("WYKONAWCA_NAZWA", "Webrunner")
WYKONAWCA_URL = os.environ.get("WYKONAWCA_URL", "https://webrunner.pl")

# --- Powiadomienia o zapytaniach -----------------------------------------
# Adresy handlowców (po przecinku). Puste = bez maila, zapytanie i tak trafia do admina.
POWIADOMIENIA_DO = [a for a in os.environ.get("POWIADOMIENIA_DO", "").split(",") if a]
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "konfigurator@localhost")
if os.environ.get("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ["EMAIL_HOST"]
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# --- Statystyki ---------------------------------------------------------
# Ustaw 0, aby wyłączyć zbieranie odsłon i zdarzeń (np. do czasu zgody cookies).
ANALITYKA_WLACZONA = os.environ.get("ANALITYKA_WLACZONA", "1") == "1"
