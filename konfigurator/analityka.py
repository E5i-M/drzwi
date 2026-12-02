"""Zbieranie statystyk ruchu i zachowań w konfiguratorze.

Odwiedzający rozpoznawany jest po losowym identyfikatorze w ciasteczku `vid`.
Nie zapisujemy IP, pełnego User-Agenta ani danych osobowych.
Pracownicy (is_staff) i boty nie są liczeni.
"""
import json
import re
import uuid
from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST

from .models import Wizyta, Zdarzenie

CIASTECZKO = "vid"
WAZNOSC_CIASTECZKA = 60 * 60 * 24 * 395  # 13 miesięcy
BOTY = re.compile(r"bot|crawl|spider|slurp|facebookexternalhit|preview|headless|lighthouse|curl|wget|python", re.I)
POMIJANE = ("/admin", "/static", "/media", "/wycena", "/zdarzenie", "/favicon")

WYSZUKIWARKI = ("google.", "bing.", "duckduckgo.", "yahoo.", "ecosia.", "yandex.", "seznam.")
SOCIAL = ("facebook.", "fb.", "instagram.", "linkedin.", "lnkd.in", "t.co", "twitter.", "x.com", "pinterest.", "youtube.", "tiktok.")
PLATNE_MEDIUM = ("cpc", "ppc", "paid", "display", "ads", "paid_social")


def urzadzenie(user_agent):
    ua = user_agent.lower()
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua):
        return "tablet"
    if "mobi" in ua or "iphone" in ua or "android" in ua:
        return "telefon"
    return "komputer"


def kanal_i_zrodlo(request):
    """Zwraca (kanał, źródło, kampania) na podstawie UTM-ów i odsyłacza."""
    q = request.GET
    zrodlo = q.get("utm_source", "").strip().lower()[:60]
    medium = q.get("utm_medium", "").strip().lower()
    kampania = q.get("utm_campaign", "").strip()[:80]
    if q.get("gclid"):  # kliknięcie w reklamę Google Ads bez UTM-ów
        medium = medium or "cpc"
        zrodlo = zrodlo or "google"
    if zrodlo:
        if medium in PLATNE_MEDIUM:
            return "platne", zrodlo, kampania
        if medium in ("email", "newsletter"):
            return "email", zrodlo, kampania
        if medium == "social" or any(zrodlo.startswith(s.rstrip(".")) for s in SOCIAL):
            return "social", zrodlo, kampania
        return "polecajace", zrodlo, kampania

    host = urlparse(request.META.get("HTTP_REFERER", "")).netloc.lower().removeprefix("www.")
    if not host or host == request.get_host().lower().removeprefix("www."):
        return "bezposrednie", "(bezpośrednie)", ""
    if any(w in host for w in WYSZUKIWARKI):
        return "organiczne", host.split(".")[0], ""
    if any(host.startswith(s) or f".{s}" in host for s in SOCIAL):
        return "social", host.split(".")[0], ""
    return "polecajace", host[:60], ""


def _liczyc(request):
    if not getattr(settings, "ANALITYKA_WLACZONA", True):
        return False
    if getattr(request, "user", None) is not None and request.user.is_authenticated and request.user.is_staff:
        return False
    return not BOTY.search(request.META.get("HTTP_USER_AGENT", ""))


class AnalitykaMiddleware:
    """Zapisuje odsłonę każdej strony HTML i nadaje odwiedzającemu identyfikator."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        vid = request.COOKIES.get(CIASTECZKO, "")
        if not re.fullmatch(r"[0-9a-f]{32}", vid):
            vid = ""
        request.odwiedzajacy = vid or uuid.uuid4().hex
        response = self.get_response(request)

        if (
            request.method == "GET"
            and response.status_code == 200
            and response.get("Content-Type", "").startswith("text/html")
            and not request.path.startswith(POMIJANE)
            and _liczyc(request)
        ):
            kanal, zrodlo, kampania = kanal_i_zrodlo(request)
            Wizyta.objects.create(
                odwiedzajacy=request.odwiedzajacy, sciezka=request.path[:200], kanal=kanal, zrodlo=zrodlo,
                kampania=kampania, urzadzenie=urzadzenie(request.META.get("HTTP_USER_AGENT", "")),
            )
            if not vid:
                response.set_cookie(CIASTECZKO, request.odwiedzajacy, max_age=WAZNOSC_CIASTECZKA,
                                    samesite="Lax", secure=request.is_secure(), httponly=True)
        return response


TYPY_Z_PRZEGLADARKI = {"start", "wybor", "widok_wnetrza", "otwarcie_drzwi", "kopiuj_link", "formularz"}
POLA_WYBORU = {"model", "kolor", "kolor_wew", "przeszklenie", "szklo", "uchwyt", "okucia", "szerokosc", "kierunek", "dodatki", "kolor_paneli"}


@require_POST
def zdarzenie(request):
    try:
        dane = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({}, status=400)
    typ = dane.get("typ") if isinstance(dane, dict) else None
    if typ not in TYPY_Z_PRZEGLADARKI:
        return JsonResponse({}, status=400)
    pole = str(dane.get("pole") or "")[:20]
    if typ == "wybor" and pole not in POLA_WYBORU:
        return JsonResponse({}, status=400)
    if _liczyc(request) and request.COOKIES.get(CIASTECZKO):
        Zdarzenie.objects.create(odwiedzajacy=request.odwiedzajacy, typ=typ, pole=pole,
                                 wartosc=str(dane.get("wartosc") or "")[:40])
    return HttpResponse(status=204)


def przypisz_zrodlo(request, zapytanie):
    """Kopiuje do zapytania kanał i źródło pierwszej wizyty klienta (atrybucja first-touch)."""
    vid = request.COOKIES.get(CIASTECZKO, "")
    zapytanie.odwiedzajacy = vid
    pierwsza = Wizyta.objects.filter(odwiedzajacy=vid).order_by("utworzono").first() if vid else None
    if pierwsza:
        zapytanie.kanal, zapytanie.zrodlo = pierwsza.kanal, pierwsza.zrodlo
    else:
        zapytanie.kanal, zapytanie.zrodlo = kanal_i_zrodlo(request)[:2]
    zapytanie.urzadzenie = urzadzenie(request.META.get("HTTP_USER_AGENT", ""))
