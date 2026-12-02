import base64
import json
import shutil
import tempfile
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from . import konfiguracja
from .models import PobranieChecklisty, Zapytanie

TMP_MEDIA = tempfile.mkdtemp()

KONFIG = {
    "model": "horyzont", "kolor": "antracyt", "kolor_wew": "antracyt", "przeszklenie": "pas-boczny",
    "szklo": "satyna", "uchwyt": "pochwyt-80", "okucia": "inox", "szerokosc": 90, "kierunek": "lewe",
    "dodatki": [], "numer": "",
}
KONTAKT = {"imie": "Jan Kowalski", "email": "jan@example.com", "telefon": "500 600 700", "miejscowosc": "30-001",
           "wiadomosc": "", "montaz": True, "zgoda": True}
# najmniejszy poprawny nagłówek JPEG wystarczy do testu
JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 100).decode()


@override_settings(MEDIA_ROOT=TMP_MEDIA, POWIADOMIENIA_DO=["handlowiec@example.com"])
class KonfiguratorTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("zaladuj_oferte", stdout=open("/dev/null", "w"))

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def post(self, nazwa, dane):
        return self.client.post(reverse(nazwa), json.dumps(dane), content_type="application/json")

    def test_strona_konfiguratora(self):
        odp = self.client.get(reverse("konfigurator"))
        self.assertContains(odp, 'id="katalog"')
        self.assertContains(odp, "Horyzont")

    def test_wycena_sumuje_doplaty(self):
        k = {**KONFIG, "kolor_wew": "bialy", "szerokosc": 100, "okucia": "czarny", "dodatki": ["wizjer"]}
        dane = self.post("wycena", k).json()
        # 4290 model + 0 antracyt + (0 + 450) biały od środka + 690 pas + 0 satyna + 420 pochwyt + 140 czarne + 390 szer. + 90 wizjer
        self.assertEqual(Decimal(dane["suma"]), Decimal("6470"))

    def test_przeszklenie_niedozwolone_dla_modelu(self):
        odp = self.post("wycena", {**KONFIG, "model": "klasyk", "przeszklenie": "bulaj"})
        self.assertEqual(odp.status_code, 400)
        self.assertIn("przeszklenie", odp.json()["bledy"])

    def test_numer_wymagany_przy_dodatku(self):
        odp = self.post("wycena", {**KONFIG, "dodatki": ["numer"]})
        self.assertIn("numer", odp.json()["bledy"])
        odp = self.post("wycena", {**KONFIG, "dodatki": ["numer"], "numer": "12a"})
        self.assertEqual(odp.status_code, 200)
        self.assertIn("Numer domu: 12A", json.dumps(odp.json(), ensure_ascii=False))

    def test_kolory_ral_i_indywidualny(self):
        # 4290 + RAL na zewnątrz 690 + kolor indywidualny od środka (990 + 450) + 690 pas + 420 pochwyt
        k = {**KONFIG, "kolor": "ral-3004", "kolor_wew": "hex-2e4a62"}
        dane = self.post("wycena", k).json()
        self.assertEqual(Decimal(dane["suma"]), Decimal("7530"))
        tekst = json.dumps(dane, ensure_ascii=False)
        self.assertIn("RAL 3004 Czerwień purpurowa", tekst)
        self.assertIn("Kolor indywidualny #2E4A62", tekst)
        for zly in ("ral-1234", "hex-zzzzzz", "hex-12345", "nie-ma"):
            self.assertEqual(self.post("wycena", {**KONFIG, "kolor": zly}).status_code, 400, zly)

    def test_kolor_paneli(self):
        baza = Decimal(self.post("wycena", KONFIG).json()["suma"])
        doplata = lambda k: Decimal(self.post("wycena", k).json()["suma"]) - baza  # noqa: E731
        self.assertEqual(doplata({**KONFIG, "kolor_paneli": "czarny"}), Decimal("480"))      # 290 + 190 dopłaty koloru
        self.assertEqual(doplata({**KONFIG, "kolor_paneli": "ral-9006"}), Decimal("490"))
        self.assertEqual(doplata({**KONFIG, "kolor_paneli": "hex-c9a66b"}), Decimal("690"))
        self.assertEqual(doplata({**KONFIG, "kolor_paneli": "antracyt"}), Decimal("0"))       # jak skrzydło
        # model gładki nie ma paneli: kolor paneli jest pomijany
        wybor, bledy = konfiguracja.waliduj({**KONFIG, "model": "linea", "kolor_paneli": "czarny"})
        self.assertEqual(bledy, {})
        self.assertIsNone(wybor.kolor_paneli)

    def test_zapytanie_z_kolorem_ral(self):
        k = {**KONFIG, "kolor": "ral-6005", "kolor_paneli": "ral-9006"}
        self.post("wyslij_zapytanie", {"konfiguracja": k, "kontakt": KONTAKT})
        z = Zapytanie.objects.get()
        self.assertIsNone(z.kolor)
        self.assertEqual(z.konfiguracja["kolor_paneli"], "ral-9006")
        self.assertIn("k=ral-6005", z.link_konfiguracji())
        self.assertIn("kp=ral-9006", z.link_konfiguracji())

    def test_otoczenie_zapisywane_bez_wplywu_na_cene(self):
        baza = self.post("wycena", KONFIG).json()["suma"]
        k = {**KONFIG, "elewacja": "cegla", "sciany_wew": "ral-6019", "podloga": "<script>"}
        self.assertEqual(self.post("wycena", k).json()["suma"], baza)
        self.post("wyslij_zapytanie", {"konfiguracja": k, "kontakt": KONTAKT})
        z = Zapytanie.objects.get()
        self.assertEqual(z.konfiguracja["elewacja"], "cegla")
        self.assertEqual(z.konfiguracja["sciany_wew"], "ral-6019")
        self.assertNotIn("podloga", z.konfiguracja)  # niepoprawny kod pominięty
        self.assertIn("e=cegla", z.link_konfiguracji())
        self.assertIn("sw=ral-6019", z.link_konfiguracji())

    def test_bez_przeszklenia_szklo_pomijane(self):
        wybor, bledy = konfiguracja.waliduj({**KONFIG, "przeszklenie": "brak", "szklo": "nie-ma"})
        self.assertEqual(bledy, {})
        self.assertIsNone(wybor.szklo)

    def test_zapytanie_zapisuje_konfiguracje_i_podglad(self):
        odp = self.post("wyslij_zapytanie", {"konfiguracja": KONFIG, "kontakt": KONTAKT, "podglad": JPEG})
        self.assertEqual(odp.status_code, 200, odp.content)
        z = Zapytanie.objects.get()
        self.assertEqual(z.model.kod, "horyzont")
        self.assertEqual(z.cena_orientacyjna, Decimal("5400"))
        self.assertTrue(z.montaz)
        self.assertTrue(z.podglad.name.endswith(".jpg"))
        self.assertIn("m=horyzont", z.link_konfiguracji())
        self.assertNotIn("kw=", z.link_konfiguracji())  # ten sam kolor od środka nie trafia do linku
        self.assertEqual(odp.json()["url"], reverse("dziekujemy", args=[z.token]))
        from django.core import mail
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(z.numer, mail.outbox[0].subject)

    def test_zapytanie_bez_zgody_odrzucone(self):
        odp = self.post("wyslij_zapytanie", {"konfiguracja": KONFIG, "kontakt": {**KONTAKT, "zgoda": False}})
        self.assertEqual(odp.status_code, 400)
        self.assertIn("zgoda", odp.json()["bledy"])
        self.assertFalse(Zapytanie.objects.exists())

    def test_falszywy_podglad_ignorowany(self):
        falszywy = "data:image/jpeg;base64," + base64.b64encode(b"<script>").decode()
        self.post("wyslij_zapytanie", {"konfiguracja": KONFIG, "kontakt": KONTAKT, "podglad": falszywy})
        self.assertFalse(Zapytanie.objects.get().podglad)

    def test_checklista_wymaga_formularza(self):
        self.assertRedirects(self.client.get(reverse("checklista_pobierz")), reverse("checklista"))
        odp = self.client.post(reverse("checklista"), {"email": "a@firma.pl", "firma": "Firma", "zgoda_rodo": "on"})
        self.assertRedirects(odp, reverse("checklista_pobierz"))
        self.assertEqual(PobranieChecklisty.objects.get().email, "a@firma.pl")
        self.assertContains(self.client.get(reverse("checklista_pobierz")), "Ceny")

    def test_admin_zapytania(self):
        self.post("wyslij_zapytanie", {"konfiguracja": KONFIG, "kontakt": KONTAKT, "podglad": JPEG})
        call_command("utworz_demo_admina", stdout=open("/dev/null", "w"))
        self.client.login(username="admin", password="demoadmin")
        z = Zapytanie.objects.get()
        self.assertContains(self.client.get(reverse("admin:konfigurator_zapytanie_changelist")), z.numer)
        self.assertContains(self.client.get(reverse("admin:konfigurator_zapytanie_change", args=[z.pk])), "Otwórz tę konfigurację")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class StatystykiTest(TestCase):
    UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148"

    @classmethod
    def setUpTestData(cls):
        call_command("zaladuj_oferte", stdout=open("/dev/null", "w"))

    def test_odslona_ciasteczko_i_zrodlo(self):
        from .models import Wizyta
        odp = self.client.get("/?utm_source=google&utm_medium=cpc&utm_campaign=wiosna", HTTP_USER_AGENT=self.UA)
        self.assertIn("vid", odp.cookies)
        w = Wizyta.objects.get()
        self.assertEqual((w.kanal, w.zrodlo, w.kampania, w.urzadzenie), ("platne", "google", "wiosna", "telefon"))
        self.client.get("/checklista/", HTTP_REFERER="https://www.google.pl/search?q=drzwi", HTTP_USER_AGENT=self.UA)
        self.assertEqual(Wizyta.objects.count(), 2)
        self.assertEqual(Wizyta.objects.values("odwiedzajacy").distinct().count(), 1)

    def test_boty_i_pracownicy_nie_sa_liczeni(self):
        from django.contrib.auth import get_user_model
        from .models import Wizyta
        self.client.get("/", HTTP_USER_AGENT="Googlebot/2.1")
        get_user_model().objects.create_user("szef", password="x", is_staff=True)
        self.client.login(username="szef", password="x")
        self.client.get("/", HTTP_USER_AGENT=self.UA)
        self.assertFalse(Wizyta.objects.exists())

    def test_zdarzenia_i_atrybucja_zapytania(self):
        from .models import Zdarzenie
        self.client.get("/", HTTP_REFERER="https://www.facebook.com/", HTTP_USER_AGENT=self.UA)
        post = lambda url, d: self.client.post(url, json.dumps(d), content_type="application/json", HTTP_USER_AGENT=self.UA)  # noqa: E731
        self.assertEqual(post(reverse("zdarzenie"), {"typ": "wybor", "pole": "model", "wartosc": "linea"}).status_code, 204)
        self.assertEqual(post(reverse("zdarzenie"), {"typ": "hack"}).status_code, 400)
        self.assertEqual(post(reverse("zdarzenie"), {"typ": "wybor", "pole": "haslo"}).status_code, 400)
        post(reverse("wyslij_zapytanie"), {"konfiguracja": KONFIG, "kontakt": KONTAKT})
        z = Zapytanie.objects.get()
        self.assertEqual((z.kanal, z.zrodlo, z.urzadzenie), ("social", "facebook", "telefon"))
        self.assertEqual(set(Zdarzenie.objects.values_list("typ", flat=True)), {"wybor", "zapytanie"})

    def test_status_ustawia_daty_sprzedazy(self):
        call_command("generuj_dane_demo", dni=3, stdout=open("/dev/null", "w"))
        self.client.post(reverse("wyslij_zapytanie"), json.dumps({"konfiguracja": KONFIG, "kontakt": KONTAKT}), content_type="application/json")
        z = Zapytanie.objects.get(email="jan@example.com")
        self.assertIsNone(z.data_kontaktu)
        z.status = "zamowienie"
        z.save()
        self.assertIsNotNone(z.data_kontaktu)
        self.assertIsNotNone(z.data_zamowienia)
        self.assertEqual(z.wartosc_zamowienia, z.cena_orientacyjna)

    def test_dashboard_i_eksport(self):
        call_command("generuj_dane_demo", dni=40, stdout=open("/dev/null", "w"))
        call_command("utworz_demo_admina", stdout=open("/dev/null", "w"))
        self.client.login(username="admin", password="demoadmin")
        for dni in (7, 30, 90, 365):
            odp = self.client.get(reverse("statystyki"), {"dni": dni})
            self.assertContains(odp, "Lejek konfiguratora")
        self.assertContains(self.client.get(reverse("admin:index")), "Otwórz pełne statystyki")
        csv_ = self.client.get(reverse("statystyki_csv"), {"dni": 30})
        self.assertEqual(csv_["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("Numer;Data;Status", csv_.content.decode("utf-8-sig"))

    def test_dashboard_wymaga_logowania(self):
        self.assertEqual(self.client.get(reverse("statystyki")).status_code, 302)
