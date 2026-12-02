import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Pozycja(models.Model):
    """Wspólne pola dla elementów oferty, którymi zarządza producent w adminie."""

    nazwa = models.CharField(max_length=80)
    kod = models.SlugField(max_length=40, unique=True, help_text="Krótki identyfikator, używany w linkach do konfiguracji.")
    kolejnosc = models.PositiveSmallIntegerField(default=0)
    aktywny = models.BooleanField(default=True, help_text="Odznacz, aby ukryć w konfiguratorze bez usuwania.")

    class Meta:
        abstract = True
        ordering = ["kolejnosc", "nazwa"]

    def __str__(self):
        return self.nazwa


class Przeszklenie(Pozycja):
    UKLADY = [
        ("brak", "Bez przeszklenia"),
        ("pas_boczny", "Pas pionowy przy zawiasach"),
        ("pas_srodek", "Pas pionowy na środku"),
        ("trzy_okienka", "Trzy okienka"),
        ("bulaj", "Okrągłe (bulaj)"),
        ("gorne", "Poziome u góry"),
    ]
    uklad = models.CharField(max_length=20, choices=UKLADY, help_text="Kształt otworu w podglądzie 3D.")
    doplata = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta(Pozycja.Meta):
        verbose_name = "przeszklenie"
        verbose_name_plural = "przeszklenia"


class RodzajSzkla(Pozycja):
    odcien = models.CharField(max_length=7, default="#dfe8ea", help_text="Kolor szyby w podglądzie (HEX).")
    matowe = models.BooleanField(default=False, help_text="Szyba rozprasza światło (mleczna, satynowa).")
    doplata = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta(Pozycja.Meta):
        verbose_name = "rodzaj szkła"
        verbose_name_plural = "rodzaje szkła"


class ModelDrzwi(Pozycja):
    WZORY = [
        ("gladkie", "Gładkie skrzydło"),
        ("frezy_poziome", "Frezy poziome"),
        ("frezy_pionowe", "Frezy pionowe"),
        ("kasetony", "Kasetony"),
        ("ramka", "Ramka inox"),
        ("listwa", "Listwa aluminiowa"),
    ]
    wzor = models.CharField(max_length=20, choices=WZORY, help_text="Zdobienie skrzydła w podglądzie 3D.")
    opis = models.CharField(max_length=200, blank=True)
    cena_bazowa = models.DecimalField(max_digits=9, decimal_places=2, help_text="Cena brutto za skrzydło 90 cm z ościeżnicą.")
    przeszklenia = models.ManyToManyField(
        Przeszklenie, blank=True, related_name="modele",
        help_text="Dozwolone przeszklenia. Puste = wszystkie.",
    )

    class Meta(Pozycja.Meta):
        verbose_name = "model drzwi"
        verbose_name_plural = "modele drzwi"


class Kolor(Pozycja):
    FAKTURY = [("gladka", "Gładka / mat"), ("drewno", "Okleina drewnopodobna"), ("struktura", "Struktura")]
    hex = models.CharField("kolor (HEX)", max_length=7)
    faktura = models.CharField(max_length=12, choices=FAKTURY, default="gladka")
    oznaczenie = models.CharField(max_length=30, blank=True, help_text="Np. RAL 7016.")
    doplata = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta(Pozycja.Meta):
        verbose_name = "kolor"
        verbose_name_plural = "kolory"


class Dodatek(Pozycja):
    GRUPY = [("uchwyt", "Uchwyt (wybór jednego)"), ("wyposazenie", "Wyposażenie (dowolnie wiele)")]
    EFEKTY = [
        ("klamka", "Klamka z szyldem"),
        ("pochwyt_krotki", "Pochwyt 80 cm"),
        ("pochwyt_dlugi", "Pochwyt 160 cm"),
        ("wizjer", "Wizjer"),
        ("czytnik", "Czytnik linii papilarnych"),
        ("doswietle", "Doświetle boczne"),
        ("naswietle", "Naświetle górne"),
        ("numer", "Numer domu"),
    ]
    grupa = models.CharField(max_length=12, choices=GRUPY)
    efekt = models.CharField(max_length=20, choices=EFEKTY, help_text="Co pojawia się w podglądzie 3D.")
    opis = models.CharField(max_length=160, blank=True)
    doplata = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta(Pozycja.Meta):
        verbose_name = "dodatek"
        verbose_name_plural = "dodatki"


class Zapytanie(models.Model):
    STATUSY = [
        ("nowe", "Nowe"),
        ("w_kontakcie", "W kontakcie"),
        ("oferta", "Oferta wysłana"),
        ("zamowienie", "Zamówienie"),
        ("zamkniete", "Zamknięte"),
    ]

    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    utworzono = models.DateTimeField(default=timezone.now, editable=False)
    status = models.CharField(max_length=12, choices=STATUSY, default="nowe")

    imie = models.CharField("imię i nazwisko", max_length=120)
    email = models.EmailField("e-mail")
    telefon = models.CharField(max_length=30, blank=True)
    miejscowosc = models.CharField("miejscowość / kod pocztowy", max_length=80, blank=True)
    montaz = models.BooleanField("potrzebuje montażu", default=False)
    wiadomosc = models.TextField(blank=True)

    model = models.ForeignKey(ModelDrzwi, null=True, on_delete=models.SET_NULL, related_name="zapytania")
    kolor = models.ForeignKey(Kolor, null=True, on_delete=models.SET_NULL, related_name="zapytania")
    konfiguracja = models.JSONField(help_text="Kody wybranych opcji (do odtworzenia konfiguracji).")
    podsumowanie = models.JSONField(help_text="Nazwy i dopłaty w chwili wysłania zapytania.")
    cena_orientacyjna = models.DecimalField(max_digits=10, decimal_places=2)
    podglad = models.FileField(upload_to="podglady/%Y/%m/", blank=True)

    notatki = models.TextField("notatki handlowca", blank=True)

    # --- sprzedaż ---
    handlowiec = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="zapytania", limit_choices_to={"is_staff": True})
    wartosc_zamowienia = models.DecimalField("wartość zamówienia", max_digits=10, decimal_places=2, null=True, blank=True,
                                             help_text="Kwota faktycznie sprzedana. Pusta przy zamówieniu = cena orientacyjna.")
    data_kontaktu = models.DateTimeField("pierwszy kontakt", null=True, blank=True,
                                         help_text="Ustawiana automatycznie, gdy zapytanie wyjdzie ze statusu „Nowe”.")
    data_zamowienia = models.DateTimeField(null=True, blank=True, help_text="Ustawiana automatycznie przy statusie „Zamówienie”.")

    # --- skąd przyszedł klient (pierwsza wizyta) ---
    odwiedzajacy = models.CharField(max_length=32, blank=True, db_index=True)
    kanal = models.CharField(max_length=16, blank=True)
    zrodlo = models.CharField("źródło", max_length=60, blank=True)
    urzadzenie = models.CharField(max_length=10, blank=True)

    class Meta:
        ordering = ["-utworzono"]
        verbose_name = "zapytanie ofertowe"
        verbose_name_plural = "zapytania ofertowe"

    def __str__(self):
        return f"{self.numer} · {self.imie}"

    def save(self, *args, **kwargs):
        teraz = timezone.now()
        if self.status != "nowe" and not self.data_kontaktu:
            self.data_kontaktu = teraz
        if self.status == "zamowienie":
            self.data_zamowienia = self.data_zamowienia or teraz
            if self.wartosc_zamowienia is None:
                self.wartosc_zamowienia = self.cena_orientacyjna
        super().save(*args, **kwargs)

    @property
    def numer(self):
        return f"ZAP-{self.utworzono:%Y}-{self.pk or 0:04d}"

    def link_konfiguracji(self):
        from .konfiguracja import parametry_url

        return reverse("konfigurator") + "?" + parametry_url(self.konfiguracja)


class PobranieChecklisty(models.Model):
    utworzono = models.DateTimeField(default=timezone.now, editable=False)
    email = models.EmailField("e-mail")
    firma = models.CharField(max_length=120, blank=True)
    zgoda_kontakt = models.BooleanField("zgoda na kontakt", default=False)

    class Meta:
        ordering = ["-utworzono"]
        verbose_name = "pobranie checklisty"
        verbose_name_plural = "pobrania checklisty"

    def __str__(self):
        return self.email


# ---------------------------------------------------------------------------
# Analityka. Bez danych osobowych: odwiedzający to losowy identyfikator
# z ciasteczka, nie zapisujemy IP ani pełnego User-Agenta.
# ---------------------------------------------------------------------------

KANALY = [
    ("bezposrednie", "Bezpośrednie"),
    ("organiczne", "Wyszukiwarki"),
    ("platne", "Reklamy płatne"),
    ("social", "Social media"),
    ("polecajace", "Strony polecające"),
    ("email", "E-mail / newsletter"),
]
URZADZENIA = [("komputer", "Komputer"), ("telefon", "Telefon"), ("tablet", "Tablet")]


class Wizyta(models.Model):
    """Jedna odsłona strony."""

    utworzono = models.DateTimeField(default=timezone.now, db_index=True)
    odwiedzajacy = models.CharField(max_length=32, db_index=True)
    sciezka = models.CharField(max_length=200)
    kanal = models.CharField(max_length=16, choices=KANALY)
    zrodlo = models.CharField(max_length=60)
    kampania = models.CharField(max_length=80, blank=True)
    urzadzenie = models.CharField(max_length=10, choices=URZADZENIA)

    class Meta:
        ordering = ["-utworzono"]
        verbose_name = "odsłona"
        verbose_name_plural = "odsłony"


class Zdarzenie(models.Model):
    """Interakcja w konfiguratorze."""

    TYPY = [
        ("start", "Rozpoczęcie konfiguracji"),
        ("wybor", "Zmiana opcji"),
        ("widok_wnetrza", "Widok od środka"),
        ("otwarcie_drzwi", "Otwarcie drzwi w 3D"),
        ("kopiuj_link", "Skopiowanie linku"),
        ("formularz", "Otwarcie formularza zapytania"),
        ("zapytanie", "Wysłanie zapytania"),
    ]
    utworzono = models.DateTimeField(default=timezone.now, db_index=True)
    odwiedzajacy = models.CharField(max_length=32, db_index=True)
    typ = models.CharField(max_length=16, choices=TYPY, db_index=True)
    pole = models.CharField(max_length=20, blank=True)
    wartosc = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-utworzono"]
        verbose_name = "zdarzenie"
        verbose_name_plural = "zdarzenia"
