"""Reguły konfiguratora: walidacja wyboru klienta i wycena orientacyjna.

To jedyne miejsce, w którym liczona jest cena. Przeglądarka pyta o nią
endpoint /wycena/, a przy wysyłce zapytania serwer liczy ją od nowa.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from urllib.parse import urlencode

from .models import Dodatek, Kolor, ModelDrzwi, Przeszklenie, RodzajSzkla
from .palety import katalog_ral, opis_spoza_wzornika, typ_koloru

# Szerokość skrzydła w cm -> dopłata względem standardu 90 cm
SZEROKOSCI = {80: Decimal("0"), 90: Decimal("0"), 100: Decimal("390")}
KIERUNKI = {"lewe": "Lewe (zawiasy po lewej)", "prawe": "Prawe (zawiasy po prawej)"}

# Kolor okuć: nazwa, dopłata, kolor w podglądzie
OKUCIA = {
    "inox": ("Stal szczotkowana", Decimal("0"), "#c4c8cb"),
    "czarny": ("Czarny mat", Decimal("140"), "#1d1d1f"),
    "mosiadz": ("Mosiądz szczotkowany", Decimal("290"), "#b8975a"),
}

# Inny kolor od wewnątrz niż na zewnątrz
DOPLATA_DWA_KOLORY = Decimal("450")
# Kolor skrzydła spoza wzornika (za każdą stronę)
DOPLATA_RAL = Decimal("690")
DOPLATA_WLASNY = Decimal("990")
# Panele i zdobienia w innym kolorze niż skrzydło (kasetony, frezy, ramka, listwa)
DOPLATA_PANELE = {"standard": Decimal("290"), "ral": Decimal("490"), "wlasny": Decimal("690")}
WZORY_BEZ_PANELI = {"gladkie"}
MAKS_DLUGOSC_NUMERU = 6

# Krótkie nazwy parametrów w linku do konfiguracji
KLUCZE_URL = {
    "model": "m", "kolor": "k", "kolor_wew": "kw", "przeszklenie": "p", "szklo": "s",
    "uchwyt": "u", "okucia": "o", "szerokosc": "w", "kierunek": "d", "dodatki": "x", "numer": "n",
    "kolor_paneli": "kp",
    "elewacja": "e", "sciany_wew": "sw", "podloga": "pd",
}

# Otoczenie w podglądzie 3D: nie wpływa na cenę, pomaga zobaczyć drzwi na tle domu klienta.
# typ = rodzaj tekstury w scenie (tynk, cegla, deska, beton, farba, panele, plytki)
OTOCZENIE = {
    "elewacja": [
        {"kod": "tynk-bialy", "nazwa": "Tynk biały", "typ": "tynk", "hex": "#e9e5dc"},
        {"kod": "tynk-piaskowy", "nazwa": "Tynk piaskowy", "typ": "tynk", "hex": "#d8c8ab"},
        {"kod": "tynk-szary", "nazwa": "Tynk szary", "typ": "tynk", "hex": "#a8a6a0"},
        {"kod": "tynk-grafit", "nazwa": "Tynk grafitowy", "typ": "tynk", "hex": "#4b4c4e"},
        {"kod": "cegla", "nazwa": "Cegła klinkierowa", "typ": "cegla", "hex": "#94452e"},
        {"kod": "cegla-piaskowa", "nazwa": "Cegła piaskowa", "typ": "cegla", "hex": "#c7a079"},
        {"kod": "deska", "nazwa": "Deska elewacyjna", "typ": "deska", "hex": "#8d5c36"},
        {"kod": "beton", "nazwa": "Beton architektoniczny", "typ": "beton", "hex": "#9d9b96"},
    ],
    "sciany_wew": [
        {"kod": "biel", "nazwa": "Biel ciepła", "typ": "farba", "hex": "#efe9df"},
        {"kod": "bez", "nazwa": "Beż", "typ": "farba", "hex": "#e3d5c1"},
        {"kod": "szarosc", "nazwa": "Szarość", "typ": "farba", "hex": "#c6c4bf"},
        {"kod": "szalwia", "nazwa": "Szałwia", "typ": "farba", "hex": "#b4bea7"},
        {"kod": "terakota", "nazwa": "Terakota", "typ": "farba", "hex": "#c48a6c"},
        {"kod": "grafit", "nazwa": "Grafit", "typ": "farba", "hex": "#55575a"},
    ],
    "podloga": [
        {"kod": "dab-naturalny", "nazwa": "Dąb naturalny", "typ": "panele", "hex": "#a77d4f"},
        {"kod": "dab-jasny", "nazwa": "Dąb jasny", "typ": "panele", "hex": "#cdb08a"},
        {"kod": "dab-szary", "nazwa": "Dąb szary", "typ": "panele", "hex": "#9b958b"},
        {"kod": "orzech", "nazwa": "Orzech", "typ": "panele", "hex": "#6a4a33"},
        {"kod": "plytki-jasne", "nazwa": "Płytki jasne", "typ": "plytki", "hex": "#d9d6cf"},
        {"kod": "plytki-beton", "nazwa": "Płytki betonowe", "typ": "plytki", "hex": "#8f8d89"},
    ],
}
# W elewacji i ścianach wewnętrznych można też wybrać kolor z palety RAL lub dowolny
OTOCZENIE_Z_PALETA = {"elewacja", "sciany_wew"}


def otoczenie(dane):
    """Wybrane otoczenie podglądu (tylko poprawne kody); brakujące pola są pomijane."""
    wynik = {}
    if not isinstance(dane, dict):
        return wynik
    for pole, lista in OTOCZENIE.items():
        kod = str(dane.get(pole) or "")
        if any(o["kod"] == kod for o in lista) or (pole in OTOCZENIE_Z_PALETA and typ_koloru(kod) in ("ral", "wlasny")):
            wynik[pole] = kod
    return wynik


def nazwa_otoczenia(pole, kod):
    for o in OTOCZENIE.get(pole, []):
        if o["kod"] == kod:
            return o["nazwa"]
    opis = opis_spoza_wzornika(kod)
    return opis[0] if opis else kod


@dataclass
class KolorWybrany:
    """Kolor standardowy z oferty, z palety RAL albo indywidualny."""
    kod: str
    nazwa: str
    hex: str
    typ: str                      # standard / ral / wlasny
    faktura: str = "gladka"
    doplata: Decimal = Decimal("0")
    obiekt: Kolor | None = None

    def __eq__(self, inny):
        return isinstance(inny, KolorWybrany) and inny.kod == self.kod


def rozwiaz_kolor(kod):
    typ = typ_koloru(kod)
    if typ == "standard":
        k = Kolor.objects.filter(kod=kod, aktywny=True).first() if kod else None
        if not k:
            return None
        nazwa = f"{k.nazwa} ({k.oznaczenie})" if k.oznaczenie else k.nazwa
        return KolorWybrany(k.kod, nazwa, k.hex, "standard", k.faktura, k.doplata, k)
    if typ in ("ral", "wlasny"):
        nazwa, hex_ = opis_spoza_wzornika(kod)
        return KolorWybrany(kod, nazwa, hex_, typ, "gladka", DOPLATA_RAL if typ == "ral" else DOPLATA_WLASNY)
    return None


def nazwa_koloru(kod):
    """Czytelna nazwa dowolnego kodu koloru (także nieaktywnego)."""
    opis = opis_spoza_wzornika(kod)
    if opis:
        return opis[0]
    return Kolor.objects.filter(kod=kod).values_list("nazwa", flat=True).first() or kod


@dataclass
class Wybor:
    model: ModelDrzwi
    kolor: KolorWybrany
    kolor_wew: KolorWybrany
    przeszklenie: Przeszklenie
    szklo: RodzajSzkla | None
    uchwyt: Dodatek
    okucia: str
    szerokosc: int
    kierunek: str
    dodatki: list[Dodatek] = field(default_factory=list)
    numer: str = ""
    kolor_paneli: KolorWybrany | None = None   # None = jak skrzydło

    def kody(self):
        """Postać do zapisania w bazie i odtworzenia w konfiguratorze."""
        return {
            "model": self.model.kod,
            "kolor": self.kolor.kod,
            "kolor_wew": self.kolor_wew.kod,
            "przeszklenie": self.przeszklenie.kod,
            "szklo": self.szklo.kod if self.szklo else "",
            "uchwyt": self.uchwyt.kod,
            "okucia": self.okucia,
            "szerokosc": self.szerokosc,
            "kierunek": self.kierunek,
            "dodatki": [d.kod for d in self.dodatki],
            "numer": self.numer,
            "kolor_paneli": self.kolor_paneli.kod if self.kolor_paneli else "",
        }


def dozwolone_przeszklenia(model):
    wlasne = list(model.przeszklenia.filter(aktywny=True))
    return wlasne or list(Przeszklenie.objects.filter(aktywny=True))


def _znajdz(klasa, kod, bledy, pole, **filtr):
    obiekt = klasa.objects.filter(kod=kod, aktywny=True, **filtr).first() if kod else None
    if obiekt is None:
        bledy[pole] = "Wybierz jedną z dostępnych opcji."
    return obiekt


def waliduj(dane):
    """Zwraca (Wybor, {}) albo (None, {pole: komunikat})."""
    if not isinstance(dane, dict):
        return None, {"__all__": "Nieprawidłowe dane konfiguracji."}
    bledy = {}

    model = _znajdz(ModelDrzwi, dane.get("model"), bledy, "model")
    kolor = rozwiaz_kolor(dane.get("kolor"))
    kolor_wew = rozwiaz_kolor(dane.get("kolor_wew") or dane.get("kolor"))
    for pole, wartosc in (("kolor", kolor), ("kolor_wew", kolor_wew)):
        if wartosc is None:
            bledy[pole] = "Wybierz kolor z oferty, z palety RAL albo podaj kolor HEX."
    kolor_paneli = None
    if dane.get("kolor_paneli") and model and model.wzor not in WZORY_BEZ_PANELI:
        kolor_paneli = rozwiaz_kolor(dane.get("kolor_paneli"))
        if kolor_paneli is None:
            bledy["kolor_paneli"] = "Nieznany kolor paneli."
        elif kolor and kolor_paneli == kolor:
            kolor_paneli = None  # ten sam co skrzydło = bez dopłaty
    przeszklenie = _znajdz(Przeszklenie, dane.get("przeszklenie"), bledy, "przeszklenie")
    uchwyt = _znajdz(Dodatek, dane.get("uchwyt"), bledy, "uchwyt", grupa="uchwyt")

    if model and przeszklenie and przeszklenie not in dozwolone_przeszklenia(model):
        bledy["przeszklenie"] = f"Model {model.nazwa} nie występuje z tym przeszkleniem."

    szklo = None
    if przeszklenie and przeszklenie.uklad != "brak":
        szklo = _znajdz(RodzajSzkla, dane.get("szklo"), bledy, "szklo")

    okucia = dane.get("okucia")
    if okucia not in OKUCIA:
        bledy["okucia"] = "Wybierz kolor okuć."

    try:
        szerokosc = int(dane.get("szerokosc"))
    except (TypeError, ValueError):
        szerokosc = None
    if szerokosc not in SZEROKOSCI:
        bledy["szerokosc"] = "Wybierz szerokość skrzydła."

    kierunek = dane.get("kierunek")
    if kierunek not in KIERUNKI:
        bledy["kierunek"] = "Wybierz kierunek otwierania."

    kody_dodatkow = dane.get("dodatki") or []
    if not isinstance(kody_dodatkow, list):
        kody_dodatkow = []
    dodatki = list(Dodatek.objects.filter(kod__in=kody_dodatkow, grupa="wyposazenie", aktywny=True))
    if len(dodatki) != len(set(kody_dodatkow)):
        bledy["dodatki"] = "Któryś z dodatków jest niedostępny."

    numer = ""
    if any(d.efekt == "numer" for d in dodatki):
        numer = str(dane.get("numer") or "").strip().upper()
        if not numer:
            bledy["numer"] = "Wpisz numer domu."
        elif len(numer) > MAKS_DLUGOSC_NUMERU or not all(z.isalnum() or z in "/-" for z in numer):
            bledy["numer"] = f"Numer: do {MAKS_DLUGOSC_NUMERU} znaków, litery, cyfry, „/” lub „-”."

    if bledy:
        return None, bledy
    return Wybor(model, kolor, kolor_wew, przeszklenie, szklo, uchwyt, okucia, szerokosc, kierunek, dodatki, numer, kolor_paneli), {}


def wycen(w: Wybor):
    """Zwraca (suma, pozycje) gdzie pozycje to lista {etykieta, wartosc, kwota}."""
    pozycje = [{"etykieta": "Model", "wartosc": w.model.nazwa, "kwota": w.model.cena_bazowa}]

    def dodaj(etykieta, wartosc, kwota):
        pozycje.append({"etykieta": etykieta, "wartosc": wartosc, "kwota": Decimal(kwota)})

    dodaj("Kolor zewnętrzny", w.kolor.nazwa, w.kolor.doplata)
    if w.kolor_wew != w.kolor:
        dodaj("Kolor wewnętrzny", w.kolor_wew.nazwa, w.kolor_wew.doplata + DOPLATA_DWA_KOLORY)
    else:
        dodaj("Kolor wewnętrzny", "jak zewnętrzny", 0)
    if w.model.wzor not in WZORY_BEZ_PANELI:
        if w.kolor_paneli:
            kp = w.kolor_paneli
            # przy kolorze standardowym doliczamy też jego własną dopłatę (np. okleina)
            doplata = DOPLATA_PANELE[kp.typ] + (kp.doplata if kp.typ == "standard" else 0)
            dodaj("Kolor paneli i zdobień", kp.nazwa, doplata)
        else:
            dodaj("Kolor paneli i zdobień", "jak skrzydło", 0)

    dodaj("Przeszklenie", w.przeszklenie.nazwa, w.przeszklenie.doplata)
    if w.szklo:
        dodaj("Szkło", w.szklo.nazwa, w.szklo.doplata)

    nazwa_okuc, doplata_okuc, _ = OKUCIA[w.okucia]
    dodaj("Uchwyt", w.uchwyt.nazwa, w.uchwyt.doplata)
    dodaj("Okucia", nazwa_okuc, doplata_okuc)
    dodaj("Szerokość skrzydła", f"{w.szerokosc} cm", SZEROKOSCI[w.szerokosc])
    dodaj("Kierunek", KIERUNKI[w.kierunek], 0)

    for d in w.dodatki:
        nazwa = f"{d.nazwa}: {w.numer}" if d.efekt == "numer" else d.nazwa
        dodaj("Dodatek", nazwa, d.doplata)

    suma = sum((p["kwota"] for p in pozycje), Decimal("0"))
    return suma, pozycje


def podsumowanie_json(suma, pozycje):
    """Postać gotowa do JSON-a i do zapisania w Zapytanie.podsumowanie."""
    return {
        "suma": str(suma),
        "pozycje": [{**p, "kwota": str(p["kwota"])} for p in pozycje],
    }


def parametry_url(kody):
    """Zamienia kody konfiguracji na query string (link do udostępnienia)."""
    pary = {}
    for pole, klucz in KLUCZE_URL.items():
        wartosc = kody.get(pole)
        if pole == "dodatki":
            wartosc = ",".join(wartosc or [])
        if pole == "kolor_wew" and wartosc == kody.get("kolor"):
            continue
        if wartosc not in (None, ""):
            pary[klucz] = wartosc
    return urlencode(pary)


def katalog():
    """Oferta producenta w formie dla przeglądarki (osadzana w stronie przez json_script)."""
    modele = list(ModelDrzwi.objects.filter(aktywny=True).prefetch_related("przeszklenia"))
    wszystkie_przeszklenia = list(Przeszklenie.objects.filter(aktywny=True))
    dodatki = list(Dodatek.objects.filter(aktywny=True))
    return {
        "modele": [
            {
                "kod": m.kod, "nazwa": m.nazwa, "opis": m.opis, "wzor": m.wzor,
                "cena": str(m.cena_bazowa),
                "przeszklenia": [p.kod for p in dozwolone_przeszklenia(m)],
            }
            for m in modele
        ],
        "kolory": [
            {"kod": k.kod, "nazwa": k.nazwa, "hex": k.hex, "faktura": k.faktura,
             "oznaczenie": k.oznaczenie, "doplata": str(k.doplata)}
            for k in Kolor.objects.filter(aktywny=True)
        ],
        "przeszklenia": [
            {"kod": p.kod, "nazwa": p.nazwa, "uklad": p.uklad, "doplata": str(p.doplata)}
            for p in wszystkie_przeszklenia
        ],
        "szkla": [
            {"kod": s.kod, "nazwa": s.nazwa, "odcien": s.odcien, "matowe": s.matowe, "doplata": str(s.doplata)}
            for s in RodzajSzkla.objects.filter(aktywny=True)
        ],
        "uchwyty": [
            {"kod": d.kod, "nazwa": d.nazwa, "efekt": d.efekt, "opis": d.opis, "doplata": str(d.doplata)}
            for d in dodatki if d.grupa == "uchwyt"
        ],
        "wyposazenie": [
            {"kod": d.kod, "nazwa": d.nazwa, "efekt": d.efekt, "opis": d.opis, "doplata": str(d.doplata)}
            for d in dodatki if d.grupa == "wyposazenie"
        ],
        "okucia": [
            {"kod": kod, "nazwa": n, "doplata": str(c), "hex": h} for kod, (n, c, h) in OKUCIA.items()
        ],
        "szerokosci": [{"cm": cm, "doplata": str(c)} for cm, c in SZEROKOSCI.items()],
        "kierunki": [{"kod": k, "nazwa": n} for k, n in KIERUNKI.items()],
        "klucze_url": KLUCZE_URL,
        "dwa_kolory_doplata": str(DOPLATA_DWA_KOLORY),
        "ral": katalog_ral(),
        "doplaty_kolorow": {
            "ral": str(DOPLATA_RAL), "wlasny": str(DOPLATA_WLASNY),
            "panele": {k: str(v) for k, v in DOPLATA_PANELE.items()},
        },
        "wzory_bez_paneli": sorted(WZORY_BEZ_PANELI),
        "otoczenie": OTOCZENIE,
        "otoczenie_domyslne": {pole: lista[0]["kod"] for pole, lista in OTOCZENIE.items()},
        "maks_numer": MAKS_DLUGOSC_NUMERU,
    }
