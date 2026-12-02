# Konfigurator drzwi 3D w Django (demo)

Klient producenta wybiera model drzwi, kolor (osobno z zewnątrz i od środka), przeszklenie,
rodzaj szkła, uchwyt, kolor okuć, szerokość, kierunek otwierania i dodatki. Każda zmiana
od razu pojawia się w podglądzie 3D, a cena orientacyjna przelicza się na żywo.
Zapytanie trafia do panelu handlowca z kompletem parametrów, zrzutem podglądu 3D
i linkiem, który otwiera tę samą konfigurację.

## Uruchomienie

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py zaladuj_oferte      # przykładowe modele, kolory, przeszklenia i dodatki
python manage.py utworz_demo_admina  # konto podglądu: admin / demoadmin
python manage.py generuj_dane_demo   # 200 dni przykładowego ruchu i sprzedaży do statystyk
python manage.py createsuperuser     # Twoje pełne konto
python manage.py runserver
```

- Konfigurator: http://127.0.0.1:8000
- Strona dla producentów + checklista: http://127.0.0.1:8000/checklista/
- Panel handlowca: http://127.0.0.1:8000/admin
- Statystyki (dashboard): http://127.0.0.1:8000/admin/statystyki/

Testy: `python manage.py test konfigurator`

## Co gdzie jest

| Plik | Rola |
|---|---|
| `konfigurator/models.py` | Oferta (Model drzwi, Kolor, Przeszklenie, Rodzaj szkła, Dodatek), Zapytanie, Pobranie checklisty |
| `konfigurator/konfiguracja.py` | Reguły i wycena: walidacja wyboru, wykluczenia, dopłaty, link do konfiguracji |
| `konfigurator/views.py` | Strona konfiguratora, `/wycena/`, `/zapytanie/`, checklista |
| `konfigurator/admin.py` | Panel: edycja oferty i cen, lista zapytań z podglądem i statusem |
| `konfigurator/static/konfigurator/scena.js` | Podgląd 3D (three.js), w całości proceduralny |
| `konfigurator/static/konfigurator/konfigurator.js` | Formularz, reguły w UI, link do udostępnienia, wysyłka zapytania |
| `konfigurator/checklista.py` | Treść checklisty „od czego zacząć” |
| `konfigurator/palety.py` | Paleta RAL Classic i kody kolorów spoza wzornika |
| `konfigurator/analityka.py` | Zbieranie odsłon i zdarzeń, źródła ruchu, atrybucja zapytań |
| `konfigurator/statystyki.py` | Wszystkie wyliczenia dashboardu |
| `konfigurator/admin_widoki.py` | Widok dashboardu i eksport CSV |
| `templates/admin/` | Dashboard, skrót statystyk na stronie głównej panelu, link w pasku |

## Jak działa

- **Cena liczona jest tylko na serwerze** (`konfiguracja.wycen`). Przeglądarka pyta o nią
  `/wycena/` przy każdej zmianie, a przy wysyłce zapytania serwer liczy ją od nowa.
- **Wykluczenia**: w adminie przy modelu wybierasz dozwolone przeszklenia (puste = wszystkie).
  Konfigurator wyszarza resztę, a serwer odrzuca niedozwolone połączenia.
- **Podgląd 3D** nie wymaga plików modeli. Skrzydło to wyciągnięty kształt z prawdziwymi
  otworami na szyby. Frezy, kasetony, ramki i listwy omijają otwory automatycznie.
  W adminie wybierasz tylko „wzór” modelu, „układ” przeszklenia i „efekt” dodatku.
  Okleiny drewnopodobne są generowane, kolory gładkie biorą się z pola HEX.
- **Link do konfiguracji**: adres strony zawsze odzwierciedla bieżący wybór
  (np. `/?m=klasyk&k=zloty-dab&p=gorne`). Klient może go wysłać, a handlowiec otwiera
  konfigurację klienta jednym kliknięciem z panelu.
- **Powiadomienia**: ustaw `POWIADOMIENIA_DO=handlowiec@firma.pl` i `EMAIL_HOST` (+ `EMAIL_HOST_USER`,
  `EMAIL_HOST_PASSWORD`). Bez tego maile lądują w konsoli, a zapytania i tak są w panelu.
- **Marka**: `PRODUCENT_NAZWA`, `WYKONAWCA_NAZWA`, `WYKONAWCA_URL` w zmiennych środowiskowych.

## Kolory

- **Wzornik producenta**: kolory z panelu admina (z dopłatą ustawianą przy każdym kolorze).
- **Pełna paleta RAL Classic** (213 kolorów, wyszukiwanie po numerze i nazwie) oraz **dowolny kolor** (koło kolorów lub HEX)
  osobno dla strony zewnętrznej i wewnętrznej. Dopłaty: `DOPLATA_RAL`, `DOPLATA_WLASNY` w `konfigurator/konfiguracja.py`.
- **Kolor paneli i zdobień**: kasetony, wkładki we frezach, ramka i listwa mogą mieć inny kolor niż skrzydło
  (`DOPLATA_PANELE`). Model gładki nie ma paneli, więc opcja jest wtedy ukryta.
- W konfiguracji kolory zapisywane są jako `antracyt`, `ral-7016` albo `hex-2e4a62`, więc trafiają też do linku,
  zapytania, eksportu CSV i statystyk. Wartości HEX palety RAL są przybliżeniem do wyświetlania na ekranie.

## Otoczenie w podglądzie

Krok „07 Otoczenie w podglądzie” nie zmienia ceny. Pozwala zobaczyć drzwi na tle domu klienta:

- **Elewacja**: tynk (4 kolory), cegła klinkierowa i piaskowa, deska elewacyjna, beton architektoniczny,
  albo dowolny kolor tynku z palety RAL lub koła kolorów.
- **Ściany w środku**: 6 kolorów farby albo dowolny kolor z palety.
- **Podłoga w środku**: panele (4 odcienie drewna) albo płytki.

Wybór trafia do linku konfiguracji i do zapytania (handlowiec widzi go w panelu w polu „Otoczenie w podglądzie”).
Warianty są w `OTOCZENIE` w `konfigurator/konfiguracja.py`; tekstury rysuje `scena.js` (bez plików graficznych).

## Statystyki (dashboard dla firmy)

`/admin/statystyki/` (link „Statystyki” w górnym pasku panelu i skrót z 7 dni na stronie głównej panelu).
Okres: 7 / 30 / 90 dni / 12 miesięcy, z porównaniem do poprzedniego okresu tej samej długości.

| Sekcja | Co pokazuje |
|---|---|
| Kafle | przychód, zamówienia, średnia wartość zamówienia, zapytania i ich wartość, odwiedzający, odsłony, konwersja, czas pierwszej reakcji handlowca, pobrania checklisty |
| Trendy | odwiedzający dziennie, zapytania dziennie, przychód (powyżej 60 dni słupki tygodniowe) |
| Lejek konfiguratora | wejście → zmiana opcji → otwarcie formularza → zapytanie → zamówienie, plus zaangażowanie (widok od środka, otwarcie drzwi, kopiowanie linku, montaż, dwa kolory) |
| Lejek sprzedaży | zapytania wg statusu z wartością; wyniki handlowców (skuteczność, przychód, czas reakcji); alarm o zapytaniach czekających > 24 h |
| Produkty | dla modeli, kolorów, przeszkleń, szkła, uchwytów, okuć, szerokości i dodatków: ile osób oglądało, ile zapytań, konwersja, zamówienia |
| Ruch | kanały i źródła (z przychodem, atrybucja do pierwszej wizyty), kampanie UTM, urządzenia, mapa aktywności dzień × godzina, miejscowości klientów, najczęstsze strony |
| Eksport | CSV zapytań z okresu (Excel) oraz akcja „Eksportuj do CSV” na liście zapytań |

Jak zbierane są dane (`konfigurator/analityka.py`):

- **Odsłony** zapisuje middleware: kanał z UTM-ów / `gclid` / odsyłacza, typ urządzenia. Odwiedzający to losowy
  identyfikator w ciasteczku `vid` (13 miesięcy); bez IP, bez pełnego User-Agenta. Boty i zalogowani pracownicy są pomijani.
- **Zdarzenia** wysyła konfigurator do `/zdarzenie/`: start, zmiana opcji, widok od środka, otwarcie drzwi, kopiowanie linku, otwarcie formularza.
- **Sprzedaż**: handlowiec ustawia w zapytaniu status, osobę i wartość zamówienia. Data pierwszego kontaktu i data zamówienia
  ustawiają się same przy zmianie statusu; pusta wartość zamówienia = cena orientacyjna.
- **RODO / cookies**: ciasteczko analityczne zwykle wymaga zgody. Ustaw `ANALITYKA_WLACZONA=0`, dopóki nie podłączysz
  banera zgód, albo włączaj zbieranie dopiero po zgodzie.
- **Dane demo**: `generuj_dane_demo` usuwa wszystkie odsłony i zdarzenia oraz zapytania z e-mailami `@example.com`,
  a potem generuje nowe. Nie uruchamiaj go na produkcji z prawdziwymi danymi.

## Ograniczenia tej wersji

- Wizualizacja jest poglądowa; prawdziwe modele producenta (CAD, okleiny PBR) to etap wdrożenia.
- Brak wymiarów niestandardowych, eksportu do CRM/ERP i wersji dla dealerów.
- Checklista do pobrania to strona do druku („Zapisz jako PDF”), a nie gotowy plik PDF.

## Produkcja

- Ustaw `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0` i `DJANGO_ALLOWED_HOSTS` (`render.yaml` robi to na Render).
- Na Render (zmienna `RENDER`) debug jest domyślnie wyłączony. Bez `DJANGO_SECRET_KEY` klucz jest losowany
  przy każdym wdrożeniu, więc po deployu trzeba zalogować się ponownie.
- `gunicorn.conf.py` przed startem robi migracje i wczytuje ofertę z danymi demo, gdy baza jest pusta.
  Strona działa więc także wtedy, gdy Build Command to samo `pip install -r requirements.txt`.
- Na Render darmowy dysk jest ulotny: zrzuty podglądów i SQLite znikają przy restarcie. Do
  prawdziwego użycia przejdź na PostgreSQL i zewnętrzny storage plików.
- Strona ładuje three.js z jsDelivr i fonty z Google Fonts.
