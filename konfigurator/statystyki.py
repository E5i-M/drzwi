"""Wyliczenia do dashboardu w panelu admina."""
from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from .konfiguracja import OKUCIA, nazwa_koloru
from .models import KANALY, URZADZENIA, Dodatek, Kolor, ModelDrzwi, PobranieChecklisty, Przeszklenie, RodzajSzkla, Wizyta, Zapytanie, Zdarzenie

OKRESY = [(7, "7 dni"), (30, "30 dni"), (90, "90 dni"), (365, "12 miesięcy")]
OTWARTE = ("nowe", "w_kontakcie", "oferta")
NAZWY_KANALOW = dict(KANALY)
NAZWY_URZADZEN = dict(URZADZENIA)
DNI_TYGODNIA = ["Pn", "Wt", "Śr", "Cz", "Pt", "So", "Nd"]


class _NazwyKolorow(dict):
    """Nazwy kolorów standardowych, a dla RAL i kolorów indywidualnych opis wyliczany z kodu."""

    def get(self, kod, domyslna=None):
        return super().get(kod) or nazwa_koloru(kod)


def _proc(a, b):
    return round(100 * a / b, 1) if b else 0


def _zmiana(teraz, wczesniej):
    """Zmiana procentowa względem poprzedniego okresu (None gdy brak bazy)."""
    if not wczesniej:
        return None
    return round(100 * (float(teraz) - float(wczesniej)) / float(wczesniej), 1)


def _godziny(zapytania):
    czasy = [(z.data_kontaktu - z.utworzono).total_seconds() / 3600 for z in zapytania if z.data_kontaktu]
    return round(sum(czasy) / len(czasy), 1) if czasy else None


class Okres:
    def __init__(self, od, do):
        self.od, self.do = od, do

    def wizyty(self):
        return Wizyta.objects.filter(utworzono__gte=self.od, utworzono__lt=self.do)

    def zdarzenia(self):
        return Zdarzenie.objects.filter(utworzono__gte=self.od, utworzono__lt=self.do)

    def zapytania(self):
        return Zapytanie.objects.filter(utworzono__gte=self.od, utworzono__lt=self.do)

    def zamowienia(self):
        return Zapytanie.objects.filter(status="zamowienie", data_zamowienia__gte=self.od, data_zamowienia__lt=self.do)

    def wskazniki(self):
        wizyty = self.wizyty()
        odwiedzajacy = wizyty.values("odwiedzajacy").distinct().count()
        konfigurujacy = self.zdarzenia().filter(typ="start").values("odwiedzajacy").distinct().count()
        zapytania = list(self.zapytania())
        zamowienia = self.zamowienia()
        przychod = zamowienia.aggregate(s=Sum("wartosc_zamowienia"))["s"] or Decimal(0)
        liczba_zamowien = zamowienia.count()
        return {
            "odwiedzajacy": odwiedzajacy,
            "odslony": wizyty.count(),
            "konfigurujacy": konfigurujacy,
            "zapytania": len(zapytania),
            "konwersja": _proc(len(zapytania), odwiedzajacy),
            "zamowienia": liczba_zamowien,
            "przychod": przychod,
            "srednia": (przychod / liczba_zamowien) if liczba_zamowien else Decimal(0),
            "wartosc_zapytan": sum((z.cena_orientacyjna for z in zapytania), Decimal(0)),
            "reakcja_h": _godziny(zapytania),
            "checklisty": PobranieChecklisty.objects.filter(utworzono__gte=self.od, utworzono__lt=self.do).count(),
        }


def _seria_dzienna(qs, pole_daty, od, dni, agregat=None):
    wartosci = {
        r["d"]: r["v"]
        for r in qs.annotate(d=TruncDate(pole_daty)).values("d").annotate(v=agregat or Count("id")).order_by()
    }
    start = timezone.localdate(od)
    return [{"x": (start + timedelta(days=i)).isoformat(), "y": float(wartosci.get(start + timedelta(days=i)) or 0)}
            for i in range(dni + 1)]


def _seria_odwiedzajacych(okres, dni):
    wiersze = okres.wizyty().annotate(d=TruncDate("utworzono")).values("d").annotate(v=Count("odwiedzajacy", distinct=True)).order_by()
    wartosci = {r["d"]: r["v"] for r in wiersze}
    start = timezone.localdate(okres.od)
    return [{"x": (start + timedelta(days=i)).isoformat(), "y": wartosci.get(start + timedelta(days=i), 0)} for i in range(dni + 1)]


def _lejek(okres):
    konfigurator = okres.wizyty().filter(sciezka="/").values("odwiedzajacy").distinct().count()
    z = okres.zdarzenia()
    unikalni = lambda typ: z.filter(typ=typ).values("odwiedzajacy").distinct().count()  # noqa: E731
    zapytania = okres.zapytania()
    etapy = [
        ("Weszli do konfiguratora", konfigurator),
        ("Zmienili choć jedną opcję", unikalni("start")),
        ("Otworzyli formularz zapytania", unikalni("formularz")),
        ("Wysłali zapytanie", zapytania.count()),
        ("Złożyli zamówienie", zapytania.filter(status="zamowienie").count()),
    ]
    pierwszy = etapy[0][1] or 1
    wynik, poprzedni = [], None
    for nazwa, n in etapy:
        wynik.append({"nazwa": nazwa, "n": n, "proc": _proc(n, pierwszy),
                      "z_poprzedniego": _proc(n, poprzedni) if poprzedni is not None else None})
        poprzedni = n
    return wynik


def _opcje(okres, pole, nazwy, zapytania, zamowione):
    """Zainteresowanie opcją (wybory w konfiguratorze) vs. zapytania i zamówienia."""
    ogladane = Counter(dict(
        okres.zdarzenia().filter(typ="wybor", pole=pole).values_list("wartosc").annotate(n=Count("odwiedzajacy", distinct=True))
    ))
    w_zapytaniach, w_zamowieniach = Counter(), Counter()
    for z in zapytania:
        wartosc = z.konfiguracja.get(pole)
        for kod in (wartosc if isinstance(wartosc, list) else [wartosc]):
            if kod in (None, ""):
                continue
            w_zapytaniach[str(kod)] += 1
            if z.pk in zamowione:
                w_zamowieniach[str(kod)] += 1
    kody = set(ogladane) | set(w_zapytaniach)
    wiersze = [
        {"kod": k, "nazwa": nazwy.get(k, k), "ogladane": ogladane.get(k, 0), "zapytania": w_zapytaniach.get(k, 0),
         "zamowienia": w_zamowieniach.get(k, 0), "udzial": _proc(w_zapytaniach.get(k, 0), len(zapytania)),
         "konwersja": _proc(w_zapytaniach.get(k, 0), ogladane.get(k, 0)) if ogladane.get(k) else None}
        for k in kody
    ]
    wiersze.sort(key=lambda w: (-w["zapytania"], -w["ogladane"]))
    maks = max((w["zapytania"] for w in wiersze), default=0) or 1
    for w in wiersze:
        w["pasek"] = round(100 * w["zapytania"] / maks)
    return wiersze


def _kanaly(okres, zapytania):
    odw = defaultdict(set)
    zrodla = defaultdict(Counter)
    for kanal, zrodlo, vid in okres.wizyty().values_list("kanal", "zrodlo", "odwiedzajacy"):
        odw[kanal].add(vid)
        zrodla[kanal][zrodlo] += 1
    zap, zam, przychod = Counter(), Counter(), defaultdict(Decimal)
    for z in zapytania:
        zap[z.kanal] += 1
        if z.status == "zamowienie":
            zam[z.kanal] += 1
            przychod[z.kanal] += z.wartosc_zamowienia or 0
    wiersze = []
    for kod, nazwa in KANALY:
        n = len(odw.get(kod, ()))
        if not n and not zap[kod]:
            continue
        wiersze.append({
            "nazwa": nazwa, "odwiedzajacy": n, "zapytania": zap[kod], "konwersja": _proc(zap[kod], n),
            "zamowienia": zam[kod], "przychod": przychod[kod],
            "zrodla": ", ".join(z for z, _ in zrodla[kod].most_common(3)),
        })
    wiersze.sort(key=lambda w: -w["odwiedzajacy"])
    maks = max((w["odwiedzajacy"] for w in wiersze), default=0) or 1
    for w in wiersze:
        w["pasek"] = round(100 * w["odwiedzajacy"] / maks)
    return wiersze


def _kampanie(okres, zapytania):
    vid_do_kampanii = {}
    licz = defaultdict(set)
    for kampania, vid in okres.wizyty().exclude(kampania="").values_list("kampania", "odwiedzajacy"):
        licz[kampania].add(vid)
        vid_do_kampanii.setdefault(vid, kampania)
    zap = Counter(vid_do_kampanii[z.odwiedzajacy] for z in zapytania if z.odwiedzajacy in vid_do_kampanii)
    wiersze = [{"nazwa": k, "odwiedzajacy": len(v), "zapytania": zap[k], "konwersja": _proc(zap[k], len(v))} for k, v in licz.items()]
    return sorted(wiersze, key=lambda w: -w["odwiedzajacy"])[:8]


def _urzadzenia(okres, zapytania):
    odw = Counter(dict(okres.wizyty().values_list("urzadzenie").annotate(n=Count("odwiedzajacy", distinct=True))))
    zap = Counter(z.urzadzenie for z in zapytania)
    suma = sum(odw.values()) or 1
    return [{"nazwa": n, "odwiedzajacy": odw[k], "udzial": _proc(odw[k], suma), "zapytania": zap[k],
             "konwersja": _proc(zap[k], odw[k])} for k, n in URZADZENIA]


def _handlowcy(zapytania):
    User = get_user_model()
    grupy = defaultdict(list)
    for z in zapytania:
        grupy[z.handlowiec_id].append(z)
    nazwy = {u.pk: (u.get_full_name() or u.username) for u in User.objects.filter(pk__in=[k for k in grupy if k])}
    wiersze = []
    for pk, lista in grupy.items():
        zam = [z for z in lista if z.status == "zamowienie"]
        wiersze.append({
            "nazwa": nazwy.get(pk, "Nieprzypisane"), "nieprzypisane": pk is None,
            "zapytania": len(lista), "otwarte": sum(z.status in OTWARTE for z in lista),
            "zamowienia": len(zam), "konwersja": _proc(len(zam), len(lista)),
            "przychod": sum((z.wartosc_zamowienia or 0 for z in zam), Decimal(0)), "reakcja_h": _godziny(lista),
        })
    return sorted(wiersze, key=lambda w: (w["nieprzypisane"], -w["przychod"]))


def _statusy():
    """Stan lejka sprzedaży teraz (niezależnie od okresu)."""
    wiersze = {r["status"]: r for r in Zapytanie.objects.values("status").annotate(n=Count("id"), wartosc=Sum("cena_orientacyjna"))}
    wynik = []
    for kod, nazwa in Zapytanie.STATUSY:
        r = wiersze.get(kod, {})
        wynik.append({"kod": kod, "nazwa": nazwa, "n": r.get("n", 0), "wartosc": r.get("wartosc") or 0})
    return wynik


def _zalegle():
    granica = timezone.now() - timedelta(hours=24)
    return Zapytanie.objects.filter(status="nowe", utworzono__lt=granica).count()


def _mapa_aktywnosci(okres):
    """Odsłony wg dnia tygodnia i godziny (czas lokalny)."""
    siatka = [[0] * 24 for _ in range(7)]
    for t in okres.wizyty().values_list("utworzono", flat=True):
        lok = timezone.localtime(t)
        siatka[lok.weekday()][lok.hour] += 1
    return {"dni": DNI_TYGODNIA, "wartosci": siatka}


def _miejscowosci(zapytania):
    licz = Counter((z.miejscowosc or "").strip().title() for z in zapytania if (z.miejscowosc or "").strip())
    return [{"nazwa": m, "n": n} for m, n in licz.most_common(8)]


def _zaangazowanie(okres, konfigurujacy):
    z = okres.zdarzenia()
    unikalni = lambda typ: z.filter(typ=typ).values("odwiedzajacy").distinct().count()  # noqa: E731
    zmiany = z.filter(typ="wybor").count()
    return [
        {"nazwa": "Średnio zmian opcji na osobę", "wartosc": round(zmiany / konfigurujacy, 1) if konfigurujacy else 0, "jednostka": ""},
        {"nazwa": "Obejrzało drzwi od środka", "wartosc": _proc(unikalni("widok_wnetrza"), konfigurujacy), "jednostka": "%"},
        {"nazwa": "Otworzyło drzwi w 3D", "wartosc": _proc(unikalni("otwarcie_drzwi"), konfigurujacy), "jednostka": "%"},
        {"nazwa": "Skopiowało link do konfiguracji", "wartosc": _proc(unikalni("kopiuj_link"), konfigurujacy), "jednostka": "%"},
    ]


def dashboard(dni):
    teraz = timezone.now()
    od = timezone.localtime(teraz - timedelta(days=dni)).replace(hour=0, minute=0, second=0, microsecond=0)
    biezacy = Okres(od, teraz)
    poprzedni = Okres(od - (teraz - od), od)

    w, wp = biezacy.wskazniki(), poprzedni.wskazniki()
    # Porównujemy tylko, gdy dane obejmują cały poprzedni okres (inaczej wychodzi np. +2000%)
    pierwsza = Wizyta.objects.order_by("utworzono").values_list("utworzono", flat=True).first()
    porownanie = bool(pierwsza and pierwsza <= poprzedni.od + timedelta(days=1))
    zmiany = {}
    if porownanie:
        zmiany = {k: _zmiana(w[k], wp[k]) for k in w if k != "reakcja_h"}
        if w["reakcja_h"] is not None and wp["reakcja_h"]:
            zmiany["reakcja_h"] = _zmiana(w["reakcja_h"], wp["reakcja_h"])

    zapytania = list(biezacy.zapytania().select_related("model", "kolor"))
    zamowione = {z.pk for z in zapytania if z.status == "zamowienie"}

    nazwy = lambda klasa: dict(klasa.objects.values_list("kod", "nazwa"))  # noqa: E731
    nazwy_kolorow = _NazwyKolorow(nazwy(Kolor))
    opcje = {
        "model": _opcje(biezacy, "model", nazwy(ModelDrzwi), zapytania, zamowione),
        "kolor": _opcje(biezacy, "kolor", nazwy_kolorow, zapytania, zamowione),
        "kolor_wew": _opcje(biezacy, "kolor_wew", nazwy_kolorow, zapytania, zamowione),
        "kolor_paneli": _opcje(biezacy, "kolor_paneli", nazwy_kolorow, zapytania, zamowione),
        "przeszklenie": _opcje(biezacy, "przeszklenie", nazwy(Przeszklenie), zapytania, zamowione),
        "szklo": _opcje(biezacy, "szklo", nazwy(RodzajSzkla), zapytania, zamowione),
        "uchwyt": _opcje(biezacy, "uchwyt", nazwy(Dodatek), zapytania, zamowione),
        "dodatki": _opcje(biezacy, "dodatki", nazwy(Dodatek), zapytania, zamowione),
        "okucia": _opcje(biezacy, "okucia", {k: v[0] for k, v in OKUCIA.items()}, zapytania, zamowione),
        "szerokosc": _opcje(biezacy, "szerokosc", {str(s): f"{s} cm" for s in (80, 90, 100)}, zapytania, zamowione),
    }
    spoza_wzornika = sum(1 for z in zapytania if any(
        str(z.konfiguracja.get(p, "")).startswith(("ral-", "hex-")) for p in ("kolor", "kolor_wew", "kolor_paneli")))
    dwukolorowe = sum(1 for z in zapytania if z.konfiguracja.get("kolor_wew") != z.konfiguracja.get("kolor"))

    return {
        "od": od, "do": teraz, "dni": dni,
        "w": w, "zmiany": zmiany, "porownanie": porownanie,
        "wykresy": {
            "odwiedzajacy": _seria_odwiedzajacych(biezacy, dni),
            "zapytania": _seria_dzienna(biezacy.zapytania(), "utworzono", od, dni),
            "przychod": _seria_dzienna(biezacy.zamowienia(), "data_zamowienia", od, dni, Sum("wartosc_zamowienia")),
            "aktywnosc": _mapa_aktywnosci(biezacy),
        },
        "lejek": _lejek(biezacy),
        "opcje": opcje,
        "dwukolorowe": _proc(dwukolorowe, len(zapytania)),
        "spoza_wzornika": _proc(spoza_wzornika, len(zapytania)),
        "kanaly": _kanaly(biezacy, zapytania),
        "kampanie": _kampanie(biezacy, zapytania),
        "urzadzenia": _urzadzenia(biezacy, zapytania),
        "handlowcy": _handlowcy(zapytania),
        "statusy": _statusy(),
        "zalegle": _zalegle(),
        "miejscowosci": _miejscowosci(zapytania),
        "zaangazowanie": _zaangazowanie(biezacy, w["konfigurujacy"]),
        "montaz": _proc(sum(z.montaz for z in zapytania), len(zapytania)),
        "ostatnie": Zapytanie.objects.select_related("model", "handlowiec")[:8],
        "strony": list(biezacy.wizyty().values("sciezka").annotate(n=Count("id"), u=Count("odwiedzajacy", distinct=True)).order_by("-n")[:6]),
    }
