from django.core.management.base import BaseCommand
from django.db import transaction

from konfigurator.models import Dodatek, Kolor, ModelDrzwi, Przeszklenie, RodzajSzkla

PRZESZKLENIA = [
    # kod, nazwa, układ, dopłata
    ("brak", "Bez przeszklenia", "brak", 0),
    ("pas-boczny", "Pas pionowy przy zawiasach", "pas_boczny", 690),
    ("pas-srodek", "Pas pionowy centralny", "pas_srodek", 690),
    ("trzy-okienka", "Trzy okienka", "trzy_okienka", 590),
    ("bulaj", "Bulaj Ø 32 cm", "bulaj", 520),
    ("gorne", "Pas poziomy u góry", "gorne", 640),
]

SZKLA = [
    # kod, nazwa, odcień, matowe, dopłata
    ("satyna", "Satyna (mleczne)", "#eef2f2", True, 0),
    ("przezroczyste", "Przezroczyste", "#d9e7ea", False, 0),
    ("grafit", "Grafitowe przyciemniane", "#5b6266", False, 180),
    ("ornament", "Ornament Chinchilla", "#e6ecea", True, 120),
]

MODELE = [
    # kod, nazwa, wzór, opis, cena, przeszklenia (puste = wszystkie)
    ("linea", "Linea", "gladkie", "Gładkie skrzydło bez podziałów. Najczystsza forma.", 3890, []),
    ("horyzont", "Horyzont", "frezy_poziome", "Poziome frezy optycznie poszerzają wejście.", 4290, []),
    ("vertica", "Vertica", "frezy_pionowe", "Pionowe frezy wydłużają sylwetkę drzwi.", 4290, ["brak", "pas-boczny", "trzy-okienka", "bulaj"]),
    ("klasyk", "Klasyk", "kasetony", "Sześć kasetonów, ponadczasowy wygląd do domów tradycyjnych.", 4590, ["brak", "gorne"]),
    ("ramka", "Ramka", "ramka", "Aplikacja ze stali wpuszczona w skrzydło.", 4790, ["brak", "pas-srodek", "trzy-okienka", "bulaj"]),
    ("prestige", "Prestige", "listwa", "Pionowa listwa aluminiowa i akcenty inox.", 5390, ["brak", "pas-boczny", "trzy-okienka"]),
]

KOLORY = [
    # kod, nazwa, hex, faktura, oznaczenie, dopłata
    ("antracyt", "Antracyt", "#383e42", "struktura", "RAL 7016", 0),
    ("bialy", "Biały", "#f1f0ea", "gladka", "RAL 9016", 0),
    ("czarny", "Czarny mat", "#1f1f21", "gladka", "RAL 9005", 190),
    ("kwarc", "Szary kwarc", "#8a8b86", "struktura", "RAL 7039", 190),
    ("zielen", "Zieleń butelkowa", "#2c3d34", "gladka", "RAL 6009", 290),
    ("zloty-dab", "Złoty dąb", "#b0773e", "drewno", "okleina", 590),
    ("orzech", "Orzech", "#6a4529", "drewno", "okleina", 590),
    ("winchester", "Winchester", "#9b6a3c", "drewno", "okleina", 590),
]

DODATKI = [
    # kod, nazwa, grupa, efekt, opis, dopłata
    ("klamka", "Klamka z szyldem", "uchwyt", "klamka", "Szyld z wkładką klasy C.", 0),
    ("pochwyt-80", "Pochwyt 80 cm", "uchwyt", "pochwyt_krotki", "Od zewnątrz pochwyt, od środka klamka.", 420),
    ("pochwyt-160", "Pochwyt 160 cm", "uchwyt", "pochwyt_dlugi", "Wysoki pochwyt, efektowny w nowoczesnych domach.", 790),
    ("wizjer", "Wizjer szerokokątny", "wyposazenie", "wizjer", "Kąt widzenia 200°.", 90),
    ("czytnik", "Czytnik linii papilarnych", "wyposazenie", "czytnik", "Otwieranie odciskiem palca, do 100 użytkowników.", 2190),
    ("doswietle", "Doświetle boczne", "wyposazenie", "doswietle", "Szklany panel 40 cm obok drzwi.", 2490),
    ("naswietle", "Naświetle górne", "wyposazenie", "naswietle", "Szklany pas 40 cm nad drzwiami.", 1790),
    ("numer", "Numer domu", "wyposazenie", "numer", "Cyfry ze stali, montowane obok drzwi.", 160),
]


class Command(BaseCommand):
    help = "Wczytuje przykładową ofertę producenta drzwi (modele, kolory, przeszklenia, dodatki)."

    @transaction.atomic
    def handle(self, *args, **opts):
        przeszklenia = {}
        for i, (kod, nazwa, uklad, doplata) in enumerate(PRZESZKLENIA):
            przeszklenia[kod], _ = Przeszklenie.objects.update_or_create(
                kod=kod, defaults={"nazwa": nazwa, "uklad": uklad, "doplata": doplata, "kolejnosc": i})

        for i, (kod, nazwa, odcien, matowe, doplata) in enumerate(SZKLA):
            RodzajSzkla.objects.update_or_create(
                kod=kod, defaults={"nazwa": nazwa, "odcien": odcien, "matowe": matowe, "doplata": doplata, "kolejnosc": i})

        for i, (kod, nazwa, wzor, opis, cena, dozwolone) in enumerate(MODELE):
            model, _ = ModelDrzwi.objects.update_or_create(
                kod=kod, defaults={"nazwa": nazwa, "wzor": wzor, "opis": opis, "cena_bazowa": cena, "kolejnosc": i})
            model.przeszklenia.set([przeszklenia[k] for k in dozwolone])

        for i, (kod, nazwa, hex_, faktura, oznaczenie, doplata) in enumerate(KOLORY):
            Kolor.objects.update_or_create(
                kod=kod, defaults={"nazwa": nazwa, "hex": hex_, "faktura": faktura, "oznaczenie": oznaczenie,
                                   "doplata": doplata, "kolejnosc": i})

        for i, (kod, nazwa, grupa, efekt, opis, doplata) in enumerate(DODATKI):
            Dodatek.objects.update_or_create(
                kod=kod, defaults={"nazwa": nazwa, "grupa": grupa, "efekt": efekt, "opis": opis,
                                   "doplata": doplata, "kolejnosc": i})

        self.stdout.write(self.style.SUCCESS(
            f"Oferta gotowa: {len(MODELE)} modeli, {len(KOLORY)} kolorów, {len(PRZESZKLENIA)} przeszkleń, {len(DODATKI)} dodatków."))
