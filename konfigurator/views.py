import base64
import binascii
import json

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import konfiguracja
from .analityka import _liczyc, przypisz_zrodlo
from .checklista import SEKCJE
from .forms import ChecklistaForm, ZapytanieForm
from .models import Zapytanie, Zdarzenie

SESJA_CHECKLISTA = "checklista_odblokowana"


def konfigurator(request):
    dane = konfiguracja.katalog()
    if not (dane["modele"] and dane["kolory"] and dane["przeszklenia"] and dane["uchwyty"]):
        return render(request, "konfigurator/brak_oferty.html")
    dane["adresy"] = {"wycena": reverse("wycena"), "zapytanie": reverse("wyslij_zapytanie"), "zdarzenie": reverse("zdarzenie")}
    dane["pola_statystyk"] = ["model", "kolor", "kolor_wew", "przeszklenie", "szklo", "uchwyt", "okucia", "szerokosc", "kierunek", "dodatki", "kolor_paneli"]
    return render(request, "konfigurator/konfigurator.html", {"katalog": dane, "form": ZapytanieForm()})


def _wczytaj_json(request):
    try:
        return json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


@require_POST
def wycena(request):
    wybor, bledy = konfiguracja.waliduj(_wczytaj_json(request))
    if bledy:
        return JsonResponse({"bledy": bledy}, status=400)
    return JsonResponse(konfiguracja.podsumowanie_json(*konfiguracja.wycen(wybor)))


def _dekoduj_podglad(data_url):
    """Zwraca (bajty, rozszerzenie) zrzutu podglądu 3D albo None."""
    if not isinstance(data_url, str):
        return None
    for prefiks, rozszerzenie, sygnatura in (
        ("data:image/jpeg;base64,", "jpg", b"\xff\xd8\xff"),
        ("data:image/png;base64,", "png", b"\x89PNG"),
    ):
        if data_url.startswith(prefiks):
            try:
                bajty = base64.b64decode(data_url[len(prefiks):], validate=True)
            except (binascii.Error, ValueError):
                return None
            if len(bajty) > settings.MAKS_ROZMIAR_ZRZUTU or not bajty.startswith(sygnatura):
                return None
            return bajty, rozszerzenie
    return None


def _powiadom_handlowcow(request, zapytanie):
    if not settings.POWIADOMIENIA_DO:
        return
    link = request.build_absolute_uri(reverse("admin:konfigurator_zapytanie_change", args=[zapytanie.pk]))
    linie = [f"{p['etykieta']}: {p['wartosc']} (+{p['kwota']} zł)" for p in zapytanie.podsumowanie["pozycje"]]
    tresc = "\n".join([
        f"Nowe zapytanie {zapytanie.numer} z konfiguratora 3D.",
        "",
        f"Klient: {zapytanie.imie}, {zapytanie.email}, tel. {zapytanie.telefon or '-'}",
        f"Miejscowość: {zapytanie.miejscowosc or '-'}  |  Montaż: {'tak' if zapytanie.montaz else 'nie'}",
        "",
        *linie,
        f"Cena orientacyjna: {zapytanie.cena_orientacyjna} zł brutto",
        "",
        f"Wiadomość: {zapytanie.wiadomosc or '-'}",
        "",
        f"Szczegóły i podgląd: {link}",
    ])
    send_mail(f"[Konfigurator] {zapytanie.numer}: {zapytanie.podsumowanie['pozycje'][0]['wartosc']}",
              tresc, None, settings.POWIADOMIENIA_DO, fail_silently=True)


@require_POST
def wyslij_zapytanie(request):
    dane = _wczytaj_json(request)
    if not isinstance(dane, dict):
        return JsonResponse({"bledy": {"__all__": "Nieprawidłowe dane."}}, status=400)

    wybor, bledy_konfiguracji = konfiguracja.waliduj(dane.get("konfiguracja"))
    form = ZapytanieForm(dane.get("kontakt") or {})
    if bledy_konfiguracji or not form.is_valid():
        bledy = {pole: lista[0] for pole, lista in form.errors.items()}
        if bledy_konfiguracji:
            bledy["__all__"] = "Konfiguracja jest niekompletna: " + "; ".join(bledy_konfiguracji.values())
        return JsonResponse({"bledy": bledy}, status=400)

    suma, pozycje = konfiguracja.wycen(wybor)
    zapytanie = form.save(commit=False)
    zapytanie.model = wybor.model
    zapytanie.kolor = wybor.kolor.obiekt  # None dla RAL i koloru indywidualnego
    zapytanie.konfiguracja = {**wybor.kody(), **konfiguracja.otoczenie(dane.get("konfiguracja"))}
    zapytanie.podsumowanie = konfiguracja.podsumowanie_json(suma, pozycje)
    zapytanie.cena_orientacyjna = suma
    przypisz_zrodlo(request, zapytanie)
    zapytanie.save()
    if zapytanie.odwiedzajacy and _liczyc(request):
        Zdarzenie.objects.create(odwiedzajacy=zapytanie.odwiedzajacy, typ="zapytanie", wartosc=wybor.model.kod)

    podglad = _dekoduj_podglad(dane.get("podglad"))
    if podglad:
        bajty, rozszerzenie = podglad
        zapytanie.podglad.save(f"{zapytanie.numer}.{rozszerzenie}", ContentFile(bajty), save=True)

    _powiadom_handlowcow(request, zapytanie)
    return JsonResponse({"url": reverse("dziekujemy", args=[zapytanie.token])})


def dziekujemy(request, token):
    zapytanie = get_object_or_404(Zapytanie, token=token)
    return render(request, "konfigurator/dziekujemy.html", {"z": zapytanie})


def checklista(request):
    if request.method == "POST":
        form = ChecklistaForm(request.POST)
        if form.is_valid():
            form.save()
            request.session[SESJA_CHECKLISTA] = True
            return redirect("checklista_pobierz")
    else:
        form = ChecklistaForm()
    return render(request, "konfigurator/checklista.html", {"form": form, "liczba_punktow": sum(len(s["punkty"]) for s in SEKCJE)})


def checklista_pobierz(request):
    if not request.session.get(SESJA_CHECKLISTA):
        return redirect("checklista")
    return render(request, "konfigurator/checklista_pobierz.html", {"sekcje": SEKCJE})
