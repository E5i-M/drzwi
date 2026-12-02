from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

admin.site.site_header = f"{settings.PRODUCENT_NAZWA}: zapytania z konfiguratora"
admin.site.site_title = "Konfigurator drzwi"
admin.site.index_title = "Oferta i zapytania"

from konfigurator import admin_widoki

urlpatterns = [
    path("admin/statystyki/", admin.site.admin_view(admin_widoki.dashboard), name="statystyki"),
    path("admin/statystyki/csv/", admin.site.admin_view(admin_widoki.eksport_csv), name="statystyki_csv"),
    path("admin/", admin.site.urls),
    path("", include("konfigurator.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERWUJ_MEDIA:
    # Wersja demo (np. Render) bez nginx: Django sam serwuje podglądy z zapytań
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
