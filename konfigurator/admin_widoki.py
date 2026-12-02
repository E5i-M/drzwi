"""Widoki dashboardu w panelu admina."""
import csv

from django.contrib import admin
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.template.response import TemplateResponse
from django.utils import timezone

from . import statystyki
from .konfiguracja import nazwa_koloru
from .models import Zapytanie


def _okres(request):
    try:
        dni = int(request.GET.get("dni", 30))
    except ValueError:
        dni = 30
    return dni if dni in dict(statystyki.OKRESY) else 30


@permission_required("konfigurator.view_zapytanie", raise_exception=True)
def dashboard(request):
    dni = _okres(request)
    kontekst = {
        **admin.site.each_context(request),
        "title": "Statystyki sprzedaży i ruchu",
        "okresy": statystyki.OKRESY,
        "s": statystyki.dashboard(dni),
    }
    return TemplateResponse(request, "admin/konfigurator/statystyki.html", kontekst)


@permission_required("konfigurator.view_zapytanie", raise_exception=True)
def eksport_csv(request):
    dni = _okres(request)
    od = timezone.now() - timezone.timedelta(days=dni)
    return csv_zapytan(Zapytanie.objects.filter(utworzono__gte=od), f"zapytania-{dni}dni")


def csv_zapytan(qs, nazwa):
    odp = HttpResponse(content_type="text/csv; charset=utf-8")
    odp["Content-Disposition"] = f'attachment; filename="{nazwa}.csv"'
    odp.write("﻿")  # Excel rozpoznaje UTF-8
    w = csv.writer(odp, delimiter=";")
    w.writerow(["Numer", "Data", "Status", "Handlowiec", "Klient", "E-mail", "Telefon", "Miejscowość", "Montaż",
                "Model", "Kolor", "Konfiguracja", "Cena orientacyjna", "Wartość zamówienia", "Pierwszy kontakt",
                "Data zamówienia", "Kanał", "Źródło", "Urządzenie"])
    for z in qs.select_related("model", "kolor", "handlowiec"):
        opis = ", ".join(f"{p['etykieta']}: {p['wartosc']}" for p in z.podsumowanie.get("pozycje", []))
        data = lambda d: timezone.localtime(d).strftime("%Y-%m-%d %H:%M") if d else ""  # noqa: E731
        w.writerow([
            z.numer, data(z.utworzono), z.get_status_display(),
            (z.handlowiec.get_full_name() or z.handlowiec.username) if z.handlowiec else "",
            z.imie, z.email, z.telefon, z.miejscowosc, "tak" if z.montaz else "nie",
            z.model.nazwa if z.model else "", nazwa_koloru(z.konfiguracja.get("kolor", "")), opis,
            str(z.cena_orientacyjna).replace(".", ","),
            str(z.wartosc_zamowienia).replace(".", ",") if z.wartosc_zamowienia is not None else "",
            data(z.data_kontaktu), data(z.data_zamowienia), z.kanal, z.zrodlo, z.urzadzenie,
        ])
    return odp
