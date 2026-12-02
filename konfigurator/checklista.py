"""Treść checklisty „Wdrożenie konfiguratora 3D drzwi: od czego zacząć”."""

SEKCJE = [
    {
        "tytul": "Cel i zakres",
        "wstep": "Zanim powstanie pierwszy model 3D, ustal, po co konfigurator ma działać.",
        "punkty": [
            "Wiem, co ma być efektem: zapytanie z parametrami, wycena orientacyjna czy zamówienie online.",
            "Wiem, kto korzysta z konfiguratora: klient indywidualny, dealer, architekt, handlowiec na spotkaniu.",
            "Mam 2–3 mierniki sukcesu, np. liczba zapytań miesięcznie, czas przygotowania oferty, odsetek zapytań kompletnych.",
            "Wybrałem linie produktów do pierwszej wersji (zwykle 1 seria, nie cały katalog).",
            "Wiem, czy konfigurator ma działać na mojej stronie, u dealerów, czy w obu miejscach.",
        ],
    },
    {
        "tytul": "Oferta i reguły",
        "wstep": "Konfigurator jest tak dobry, jak dane, które w nim siedzą.",
        "punkty": [
            "Mam listę modeli, kolorów, okleiny, przeszkleń, rodzajów szkła, uchwytów i dodatków w jednym arkuszu.",
            "Spisałem wykluczenia: które przeszklenia pasują do których modeli, które kolory są dostępne dla danej serii.",
            "Znam wymiary standardowe i wiem, czy klient może podać wymiar niestandardowy.",
            "Ustaliłem nazewnictwo kierunku otwierania (lewe/prawe, do wewnątrz/na zewnątrz), żeby klient i produkcja rozumieli to samo.",
            "Wiem, kto w firmie odpowiada za aktualizację oferty, gdy zmieni się kolekcja.",
        ],
    },
    {
        "tytul": "Ceny",
        "wstep": "Decyzja, którą najlepiej podjąć na początku, bo wpływa na cały projekt.",
        "punkty": [
            "Zdecydowałem, czy pokazuję cenę: pełną, „od”, orientacyjną, czy żadną.",
            "Mam cennik bazowy modeli i dopłaty do opcji w formie, którą da się wczytać (arkusz, eksport z ERP).",
            "Wiem, jak liczę ceny dla dealerów i klientów końcowych (rabaty, marże, VAT).",
            "Mam przygotowaną formułkę, że cena jest orientacyjna i ostateczną potwierdza handlowiec.",
        ],
    },
    {
        "tytul": "Materiały do modelu 3D",
        "wstep": "Im lepsze materiały wejściowe, tym szybciej i taniej powstaje podgląd.",
        "punkty": [
            "Mam rysunki techniczne lub pliki CAD (DXF, STEP) skrzydeł, ościeżnic i przeszkleń.",
            "Mam numery RAL / NCS kolorów i próbki lub skany okleiny drewnopodobnej.",
            "Mam zdjęcia lub modele okuć: klamek, pochwytów, wizjerów, czytników.",
            "Mam zdjęcia drzwi zamontowanych u klientów, jako punkt odniesienia dla wyglądu.",
            "Wiem, na jakich urządzeniach klienci oglądają stronę (podgląd musi działać płynnie na telefonie).",
        ],
    },
    {
        "tytul": "Proces sprzedaży",
        "wstep": "Zapytanie z konfiguratora musi szybko trafić do właściwej osoby.",
        "punkty": [
            "Wiem, kto dostaje zapytania: centrala, handlowiec z regionu, najbliższy dealer (np. według kodu pocztowego).",
            "Ustaliłem, w jakim czasie odpowiadamy na zapytanie i jakie statusy ma mieć zapytanie.",
            "Zdecydowałem, jakie dane kontaktowe są obowiązkowe, a jakie opcjonalne (krótszy formularz = więcej zapytań).",
            "Handlowcy wiedzą, jak otworzyć konfigurację klienta i zmienić ją podczas rozmowy.",
        ],
    },
    {
        "tytul": "Integracje",
        "wstep": "Nie wszystko musi być w pierwszej wersji, ale warto wiedzieć, dokąd zmierzamy.",
        "punkty": [
            "Wiem, czy zapytania mają trafiać do CRM, a jeśli tak, do którego.",
            "Wiem, czy konfiguracja ma tworzyć zlecenie w ERP lub systemie produkcyjnym.",
            "Mam ustawioną analitykę (np. GA4) i wiem, które zdarzenia mierzę: start konfiguracji, wybór modelu, wysłanie zapytania.",
            "Mam skrzynkę i domenę do wysyłki powiadomień e-mail (SPF, DKIM).",
        ],
    },
    {
        "tytul": "Strona, prawo, wdrożenie",
        "wstep": "Ostatnia prosta: gdzie konfigurator zamieszka i kto o niego zadba.",
        "punkty": [
            "Wybrałem miejsce na stronie: osobna podstrona, osadzenie na karcie produktu, wersja dla dealerów.",
            "Mam klauzulę RODO i informację, że wizualizacja ma charakter poglądowy.",
            "Zaplanowałem testy z 2–3 handlowcami i kilkoma klientami przed startem.",
            "Mam plan etapów: wersja podstawowa, potem kolejne serie, integracje i wersja dla dealerów.",
            "Wiem, kto po wdrożeniu odpowiada za utrzymanie, aktualizacje i hosting.",
        ],
    },
]
