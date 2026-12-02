from django.conf import settings


def marka(request):
    return {
        "PRODUCENT": settings.PRODUCENT_NAZWA,
        "WYKONAWCA": settings.WYKONAWCA_NAZWA,
        "WYKONAWCA_URL": settings.WYKONAWCA_URL,
    }
