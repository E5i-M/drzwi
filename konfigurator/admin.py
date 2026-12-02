from django.contrib import admin
from django.utils.html import format_html, format_html_join

from .models import Dodatek, Kolor, ModelDrzwi, PobranieChecklisty, Przeszklenie, RodzajSzkla, Zapytanie


class OfertaAdmin(admin.ModelAdmin):
    list_display = ["nazwa", "kod", "doplata", "kolejnosc", "aktywny"]
    list_editable = ["doplata", "kolejnosc", "aktywny"]
    prepopulated_fields = {"kod": ["nazwa"]}


@admin.register(ModelDrzwi)
class ModelDrzwiAdmin(OfertaAdmin):
    list_display = ["nazwa", "kod", "wzor", "cena_bazowa", "kolejnosc", "aktywny"]
    list_editable = ["cena_bazowa", "kolejnosc", "aktywny"]
    filter_horizontal = ["przeszklenia"]


@admin.register(Kolor)
class KolorAdmin(OfertaAdmin):
    list_display = ["probka", "nazwa", "oznaczenie", "faktura", "doplata", "kolejnosc", "aktywny"]
    list_display_links = ["nazwa"]
    list_filter = ["faktura"]

    @admin.display(description="")
    def probka(self, obj):
        return format_html('<span style="display:inline-block;width:22px;height:22px;border-radius:4px;background:{};border:1px solid #0002"></span>', obj.hex)


@admin.register(Przeszklenie)
class PrzeszklenieAdmin(OfertaAdmin):
    list_display = ["nazwa", "kod", "uklad", "doplata", "kolejnosc", "aktywny"]


@admin.register(RodzajSzkla)
class RodzajSzklaAdmin(OfertaAdmin):
    list_display = ["nazwa", "kod", "matowe", "doplata", "kolejnosc", "aktywny"]


@admin.register(Dodatek)
class DodatekAdmin(OfertaAdmin):
    list_display = ["nazwa", "kod", "grupa", "efekt", "doplata", "kolejnosc", "aktywny"]
    list_filter = ["grupa"]


@admin.register(Zapytanie)
class ZapytanieAdmin(admin.ModelAdmin):
    list_display = ["miniatura", "numer_zapytania", "utworzono", "imie", "miejscowosc", "model", "cena_orientacyjna",
                    "status", "handlowiec", "wartosc_zamowienia", "kanal"]
    list_display_links = ["miniatura", "numer_zapytania"]
    list_editable = ["status", "handlowiec"]
    list_filter = ["status", "handlowiec", "model", "kolor", "montaz", "kanal", "urzadzenie", "utworzono"]
    search_fields = ["imie", "email", "telefon", "miejscowosc"]
    date_hierarchy = "utworzono"
    actions = ["eksportuj_csv"]
    readonly_fields = ["numer_zapytania", "utworzono", "podglad_duzy", "konfiguracja_tabela", "otworz_konfiguracje",
                       "imie", "email", "telefon", "miejscowosc", "montaz", "wiadomosc", "cena_orientacyjna",
                       "data_kontaktu", "czas_reakcji", "otoczenie_klienta", "data_zamowienia", "kanal", "zrodlo", "urzadzenie"]
    fieldsets = [
        ("Obsługa", {"fields": ["numer_zapytania", "utworzono", "status", "handlowiec", "notatki"]}),
        ("Sprzedaż", {"fields": ["wartosc_zamowienia", "data_kontaktu", "czas_reakcji", "data_zamowienia"]}),
        ("Konfiguracja klienta", {"fields": ["podglad_duzy", "konfiguracja_tabela", "cena_orientacyjna", "otoczenie_klienta", "otworz_konfiguracje"]}),
        ("Kontakt", {"fields": ["imie", "email", "telefon", "miejscowosc", "montaz", "wiadomosc"]}),
        ("Skąd przyszedł klient", {"fields": ["kanal", "zrodlo", "urzadzenie"]}),
    ]

    @admin.action(description="Eksportuj zaznaczone do CSV (Excel)")
    def eksportuj_csv(self, request, queryset):
        from .admin_widoki import csv_zapytan
        return csv_zapytan(queryset, "zapytania")

    @admin.display(description="Otoczenie w podglądzie")
    def otoczenie_klienta(self, obj):
        from .konfiguracja import nazwa_otoczenia
        etykiety = {"elewacja": "Elewacja", "sciany_wew": "Ściany wewnątrz", "podloga": "Podłoga"}
        czesci = [f"{e}: {nazwa_otoczenia(p, obj.konfiguracja[p])}" for p, e in etykiety.items() if obj.konfiguracja.get(p)]
        return " · ".join(czesci) or "domyślne"

    @admin.display(description="Czas reakcji")
    def czas_reakcji(self, obj):
        if not obj.data_kontaktu:
            return "jeszcze bez kontaktu"
        godziny = (obj.data_kontaktu - obj.utworzono).total_seconds() / 3600
        return f"{godziny:.1f} h"

    def has_add_permission(self, request):
        return False  # zapytania przychodzą tylko z konfiguratora

    @admin.display(description="Numer", ordering="pk")
    def numer_zapytania(self, obj):
        return obj.numer

    @admin.display(description="Podgląd")
    def miniatura(self, obj):
        if not obj.podglad:
            return "-"
        return format_html('<img src="{}" style="height:56px;border-radius:4px">', obj.podglad.url)

    @admin.display(description="Podgląd 3D z chwili wysłania")
    def podglad_duzy(self, obj):
        if not obj.podglad:
            return "Brak zrzutu."
        return format_html('<a href="{0}" target="_blank"><img src="{0}" style="max-width:560px;width:100%;border-radius:6px"></a>', obj.podglad.url)

    @admin.display(description="Wybrane opcje")
    def konfiguracja_tabela(self, obj):
        wiersze = format_html_join(
            "", "<tr><th style='padding:4px 16px 4px 0'>{}</th><td style='padding:4px 16px 4px 0'>{}</td><td style='text-align:right'>{} zł</td></tr>",
            ((p["etykieta"], p["wartosc"], p["kwota"]) for p in obj.podsumowanie.get("pozycje", [])),
        )
        return format_html("<table>{}<tr><th>Razem</th><td></td><th style='text-align:right'>{} zł</th></tr></table>",
                           wiersze, obj.podsumowanie.get("suma", ""))

    @admin.display(description="Konfigurator")
    def otworz_konfiguracje(self, obj):
        return format_html('<a class="button" href="{}" target="_blank">Otwórz tę konfigurację w 3D</a>', obj.link_konfiguracji())


@admin.register(PobranieChecklisty)
class PobranieChecklistyAdmin(admin.ModelAdmin):
    list_display = ["email", "firma", "zgoda_kontakt", "utworzono"]
    list_filter = ["zgoda_kontakt"]
    search_fields = ["email", "firma"]
