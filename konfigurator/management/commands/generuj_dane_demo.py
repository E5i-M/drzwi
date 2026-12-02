"""Generuje przykładowy ruch, zdarzenia, zapytania i sprzedaż, żeby dashboard nie był pusty.

Dane demo są oznaczone: zapytania mają e-maile w domenie example.com, a handlowcy
loginy z prefiksem „demo.”. Ponowne uruchomienie najpierw je usuwa.
"""
import random
import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from konfigurator import konfiguracja
from konfigurator.models import Dodatek, Kolor, ModelDrzwi, PobranieChecklisty, Przeszklenie, RodzajSzkla, Wizyta, Zapytanie, Zdarzenie

HANDLOWCY = [("demo.anna", "Anna", "Nowak"), ("demo.piotr", "Piotr", "Zieliński"), ("demo.kasia", "Katarzyna", "Wójcik")]
IMIONA = ["Tomasz", "Agnieszka", "Michał", "Magdalena", "Paweł", "Joanna", "Krzysztof", "Monika", "Łukasz", "Ewa",
          "Jakub", "Aleksandra", "Grzegorz", "Natalia", "Wojciech", "Karolina", "Rafał", "Dorota", "Adam", "Beata"]
NAZWISKA = ["Kowalski", "Wiśniewska", "Lewandowski", "Kamińska", "Dąbrowski", "Kozłowska", "Jankowski", "Mazur",
            "Kwiatkowski", "Krawczyk", "Piotrowski", "Grabowska", "Pawłowski", "Michalska", "Król", "Wieczorek"]
MIEJSCOWOSCI = [("Kraków", 9), ("Wieliczka", 4), ("Skawina", 3), ("Niepołomice", 3), ("Katowice", 5), ("Tarnów", 3),
                ("Bochnia", 2), ("Myślenice", 2), ("Rzeszów", 3), ("Warszawa", 3), ("Bielsko-Biała", 2), ("Nowy Sącz", 2)]
# kanał, źródło, kampania, waga, skłonność do zapytania
ZRODLA = [
    ("organiczne", "google", "", 34, 1.0), ("bezposrednie", "(bezpośrednie)", "", 18, 1.4),
    ("platne", "google", "drzwi-zewnetrzne-search", 16, 1.2), ("platne", "facebook", "konfigurator-3d-wiosna", 9, 0.7),
    ("social", "facebook", "", 8, 0.6), ("social", "instagram", "", 6, 0.5), ("polecajace", "forum.muratordom.pl", "", 4, 1.5),
    ("polecajace", "dealer-partner.pl", "", 2, 2.0), ("email", "newsletter", "nowe-kolory", 3, 1.6), ("organiczne", "bing", "", 1, 1.0),
]
URZADZENIA = [("telefon", 55, 0.6), ("komputer", 38, 1.4), ("tablet", 7, 0.9)]
GODZINY = [1, 1, 0, 0, 0, 1, 2, 4, 6, 8, 9, 9, 9, 8, 8, 8, 9, 11, 14, 17, 18, 15, 9, 4]
DNI = [1.0, 0.95, 0.95, 0.9, 0.85, 1.15, 1.3]  # pn..nd
# popularność opcji w konfiguratorze (kod -> waga)
WAGI = {
    "model": {"horyzont": 30, "linea": 22, "vertica": 14, "prestige": 12, "ramka": 12, "klasyk": 10},
    "kolor": {"antracyt": 40, "czarny": 14, "zloty-dab": 12, "bialy": 9, "orzech": 8, "kwarc": 7, "winchester": 6, "zielen": 4},
    "uchwyt": {"pochwyt-80": 45, "klamka": 35, "pochwyt-160": 20},
    "okucia": {"inox": 60, "czarny": 32, "mosiadz": 8},
    "szerokosc": {90: 70, 100: 20, 80: 10},
}
DODATKI = {"wizjer": 0.35, "czytnik": 0.18, "doswietle": 0.15, "naswietle": 0.1, "numer": 0.12}


def los(slownik):
    return random.choices(list(slownik), weights=list(slownik.values()))[0]


class Command(BaseCommand):
    help = "Generuje przykładowe statystyki (ruch, zdarzenia, zapytania, zamówienia)."

    def add_arguments(self, parser):
        parser.add_argument("--dni", type=int, default=200)
        parser.add_argument("--ziarno", type=int, default=42)

    @transaction.atomic
    def handle(self, *args, dni, ziarno, **opts):
        random.seed(ziarno)
        if not ModelDrzwi.objects.exists():
            self.stderr.write("Najpierw uruchom: python manage.py zaladuj_oferte")
            return
        Wizyta.objects.all().delete()
        Zdarzenie.objects.all().delete()
        Zapytanie.objects.filter(email__endswith="@example.com").delete()
        PobranieChecklisty.objects.filter(email__endswith="@example.com").delete()
        handlowcy = self.handlowcy()

        modele = {m.kod: m for m in ModelDrzwi.objects.prefetch_related("przeszklenia")}
        wagi = {**WAGI, "model": {k: v for k, v in WAGI["model"].items() if k in modele},
                "kolor": {k: v for k, v in WAGI["kolor"].items() if Kolor.objects.filter(kod=k).exists()}}
        przeszklenia_modelu = {k: [p.kod for p in konfiguracja.dozwolone_przeszklenia(m)] for k, m in modele.items()}
        szkla = list(RodzajSzkla.objects.values_list("kod", flat=True))
        dodatki = set(Dodatek.objects.filter(grupa="wyposazenie").values_list("kod", flat=True))

        teraz = timezone.now()
        wizyty, zdarzenia, zapytania = [], [], []
        for d in range(dni, -1, -1):
            dzien = timezone.localtime(teraz - timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
            trend = 0.55 + 0.45 * (1 - d / dni)              # ruch rośnie z czasem
            kampania = 1.6 if 20 <= d <= 34 else 1.0         # kampania wiosenna
            n = int(random.gauss(95, 12) * trend * kampania * DNI[dzien.weekday()])
            for _ in range(max(0, n)):
                godz = random.choices(range(24), weights=GODZINY)[0]
                t = dzien + timedelta(hours=godz, minutes=random.randint(0, 59), seconds=random.randint(0, 59))
                if t > teraz:
                    continue
                self.odwiedzajacy(t, teraz, wagi, przeszklenia_modelu, szkla, dodatki, kampania, wizyty, zdarzenia, zapytania)

        Wizyta.objects.bulk_create(wizyty, batch_size=2000)
        Zdarzenie.objects.bulk_create(zdarzenia, batch_size=2000)
        self.zapisz_zapytania(zapytania, handlowcy, teraz)
        for i in range(int(dni * 0.35)):
            PobranieChecklisty.objects.create(
                email=f"lead{i}@example.com", firma=random.choice(["Drzwi-Pol", "Stolbud", "DoorTech", "Okna i Drzwi Sp. z o.o.", ""]),
                zgoda_kontakt=random.random() < 0.6, utworzono=teraz - timedelta(days=random.uniform(0, dni)))

        self.stdout.write(self.style.SUCCESS(
            f"Dane demo: {len(wizyty)} odsłon, {len(zdarzenia)} zdarzeń, {len(zapytania)} zapytań z {dni} dni."))

    def handlowcy(self):
        User = get_user_model()
        wynik = []
        for login, imie, nazwisko in HANDLOWCY:
            u, nowy = User.objects.get_or_create(username=login, defaults={"first_name": imie, "last_name": nazwisko, "is_staff": True})
            if nowy:
                u.set_unusable_password()
                u.save()
            wynik.append(u)
        return wynik

    def odwiedzajacy(self, t, teraz, wagi, przeszklenia_modelu, szkla, dodatki, kampania, wizyty, zdarzenia, zapytania):
        vid = uuid.uuid4().hex
        zrodla = [z for z in ZRODLA if z[2] != "konfigurator-3d-wiosna" or kampania > 1]
        kanal, zrodlo, kamp, _, sklonnosc = random.choices(zrodla, weights=[z[3] * (3 if z[2] == "konfigurator-3d-wiosna" else 1) for z in zrodla])[0]
        urz, _, sklonnosc_urz = random.choices(URZADZENIA, weights=[u[1] for u in URZADZENIA])[0]

        def wizyta(sciezka, dt):
            wizyty.append(Wizyta(utworzono=dt, odwiedzajacy=vid, sciezka=sciezka, kanal=kanal, zrodlo=zrodlo, kampania=kamp, urzadzenie=urz))

        def zdarz(typ, dt, pole="", wartosc=""):
            zdarzenia.append(Zdarzenie(utworzono=dt, odwiedzajacy=vid, typ=typ, pole=pole, wartosc=str(wartosc)))

        if random.random() < 0.07:  # wejście tylko na stronę dla producentów
            wizyta("/checklista/", t)
            return
        wizyta("/", t)
        if random.random() > 0.62:  # odbicie bez interakcji
            return

        dt = t + timedelta(seconds=random.randint(5, 40))
        zdarz("start", dt)
        k = {"model": los(wagi["model"]), "kolor": los(wagi["kolor"]), "uchwyt": los(wagi["uchwyt"]),
             "okucia": los(wagi["okucia"]), "szerokosc": los(wagi["szerokosc"]), "kierunek": random.choice(["lewe", "prawe"]),
             "dodatki": [d for d, p in DODATKI.items() if d in dodatki and random.random() < p]}
        if random.random() < 0.09:  # kolor z palety RAL spoza wzornika
            k["kolor"] = "ral-" + random.choice(["7016", "7021", "9005", "3004", "5011", "6009", "7039", "8017", "7035", "6005"])
        elif random.random() < 0.015:  # kolor indywidualny
            k["kolor"] = "hex-" + random.choice(["5a6b4f", "8c2f39", "2e4a62", "c9a66b"])
        k["kolor_wew"] = k["kolor"] if random.random() < 0.7 else random.choice(["bialy", "bialy", "bialy", "ral-9010", "ral-9001"])
        if random.random() < 0.22:  # panele i zdobienia w innym kolorze
            k["kolor_paneli"] = random.choice(["czarny", "czarny", "zloty-dab", "orzech", "ral-9006", "ral-7016", "ral-1036", "bialy"])
        dozwolone = przeszklenia_modelu[k["model"]]
        k["przeszklenie"] = random.choice(dozwolone + [p for p in dozwolone if p != "brak"])
        k["szklo"] = "" if k["przeszklenie"] == "brak" else random.choices(szkla, weights=[50, 20, 18, 12][: len(szkla)])[0]
        k["numer"] = str(random.randint(1, 120)) if "numer" in k["dodatki"] else ""

        # oglądane warianty: kilka "przymiarek" przed ostateczną konfiguracją
        for _ in range(random.randint(1, 9)):
            dt += timedelta(seconds=random.randint(4, 50))
            pole = random.choice(["model", "kolor", "kolor", "przeszklenie", "uchwyt", "okucia", "szerokosc"])
            wartosc = los(wagi[pole]) if pole in wagi else random.choice(dozwolone)
            zdarz("wybor", dt, pole, wartosc)
        for pole in ("model", "kolor", "przeszklenie", "uchwyt", "okucia", "szklo", "kolor_paneli"):
            if k.get(pole):
                dt += timedelta(seconds=random.randint(3, 30))
                zdarz("wybor", dt, pole, k[pole])
        for d in k["dodatki"]:
            zdarz("wybor", dt, "dodatki", d)
        for typ, p in (("widok_wnetrza", 0.38), ("otwarcie_drzwi", 0.31), ("kopiuj_link", 0.06)):
            if random.random() < p:
                zdarz(typ, dt + timedelta(seconds=random.randint(1, 60)), "", "")

        if random.random() < 0.075 * sklonnosc * sklonnosc_urz:
            dt += timedelta(seconds=random.randint(20, 120))
            zdarz("formularz", dt, "model", k["model"])
            if random.random() < 0.58:
                dt += timedelta(seconds=random.randint(40, 200))
                zdarz("zapytanie", dt, "", k["model"])
                zapytania.append((k, dt, vid, kanal, zrodlo, urz))
        elif random.random() < 0.25:  # wraca innego dnia, ogląda jeszcze raz
            powrot = t + timedelta(days=random.uniform(1, 6))
            if powrot < teraz:
                wizyta("/", powrot)

    def zapisz_zapytania(self, zapytania, handlowcy, teraz):
        miejsca = dict(MIEJSCOWOSCI)
        szybkosc = {h.pk: s for h, s in zip(handlowcy, (3, 9, 18))}       # średni czas reakcji [h]
        skutecznosc = {h.pk: s for h, s in zip(handlowcy, (0.34, 0.27, 0.22))}
        nowe = []
        for i, (k, dt, vid, kanal, zrodlo, urz) in enumerate(zapytania):
            wybor, bledy = konfiguracja.waliduj(k)
            if bledy:
                continue
            suma, pozycje = konfiguracja.wycen(wybor)
            imie, nazwisko = random.choice(IMIONA), random.choice(NAZWISKA)
            if imie.endswith("a") and nazwisko.endswith("ski"):
                nazwisko = nazwisko[:-1] + "a"
            wiek_h = (teraz - dt).total_seconds() / 3600
            h = random.choice(handlowcy)
            z = Zapytanie(
                utworzono=dt, imie=f"{imie} {nazwisko}", email=f"klient{i}@example.com",
                telefon=f"5{random.randint(10, 99)} {random.randint(100, 999)} {random.randint(100, 999)}",
                miejscowosc=random.choices(list(miejsca), weights=list(miejsca.values()))[0],
                montaz=random.random() < 0.72, model=wybor.model, kolor=wybor.kolor.obiekt, konfiguracja=wybor.kody(),
                podsumowanie=konfiguracja.podsumowanie_json(suma, pozycje), cena_orientacyjna=suma,
                odwiedzajacy=vid, kanal=kanal, zrodlo=zrodlo, urzadzenie=urz, status="nowe",
            )
            reakcja = random.expovariate(1 / szybkosc[h.pk])
            if wiek_h > reakcja + 1 or wiek_h > 30:
                z.handlowiec = h
                z.data_kontaktu = dt + timedelta(hours=min(reakcja, max(0.2, wiek_h - 0.5)))
                z.status = "w_kontakcie"
                if wiek_h > 72:
                    z.status = "oferta"
                if wiek_h > 24 * 10:
                    r = random.random()
                    p_zam = skutecznosc[h.pk] * (1.3 if z.montaz else 0.9)
                    if r < p_zam:
                        z.status = "zamowienie"
                        z.data_zamowienia = dt + timedelta(days=random.uniform(6, min(28, wiek_h / 24)))
                        montaz = Decimal(random.choice([650, 750, 890])) if z.montaz else Decimal(0)
                        z.wartosc_zamowienia = (suma * Decimal(random.uniform(0.93, 1.04)) + montaz).quantize(Decimal("1"))
                    elif r < p_zam + 0.45:
                        z.status = "zamkniete"
            nowe.append(z)
        # bulk_create pomija automatykę z save(), bo daty są historyczne
        Zapytanie.objects.bulk_create(nowe)
