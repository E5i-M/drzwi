"""Paleta RAL Classic i obsługa kolorów spoza wzornika producenta.

Kody kolorów w konfiguracji:
  "antracyt"     – kolor standardowy z panelu admina (model Kolor),
  "ral-7016"     – dowolny kolor z palety RAL Classic,
  "hex-a1b2c3"   – kolor indywidualny wskazany przez klienta (dobieramy lakier).
Wartości HEX są przybliżeniem do wyświetlania na ekranie.
"""
import re

RAL_DANE = """
1000 CDBA88 Beż zielonkawy|1001 D0B084 Beż|1002 D2AA6D Beż piaskowy|1003 F9A900 Żółty sygnałowy|1004 E49E00 Żółty złocisty
1005 CB8E00 Żółty miodowy|1006 E29000 Żółty kukurydziany|1007 E88C00 Żółty narcyzowy|1011 AF804F Beż brązowy|1012 DDAF27 Żółty cytrynowy
1013 E3D9C6 Biała perła|1014 DDC49A Kość słoniowa|1015 E6D2B5 Kość słoniowa jasna|1016 F1DD38 Żółty siarkowy|1017 F6A950 Żółty szafranowy
1018 FACA30 Żółty cynkowy|1019 A48F7A Beż szary|1020 A08F65 Żółty oliwkowy|1021 F6B600 Żółty rzepakowy|1023 F7B500 Żółty drogowy
1024 BA8F4C Żółty ochrowy|1026 FFFF00 Żółty jaskrawy|1027 A77F0E Żółty curry|1028 FF9B00 Żółty melonowy|1032 E2A300 Żółty janowcowy
1033 F99A1C Żółty daliowy|1034 EB9C52 Żółty pastelowy|1035 908370 Beż perłowy|1036 80643F Złoty perłowy|1037 F09200 Żółty słoneczny
2000 DA6E00 Żółtopomarańczowy|2001 BA481B Pomarańczowy czerwony|2002 BF3922 Pomarańczowy cynobrowy|2003 F67828 Pomarańczowy pastelowy
2004 E25303 Pomarańczowy czysty|2005 FF4D06 Pomarańczowy jaskrawy|2007 FFB200 Pomarańczowy jaskrawy jasny|2008 ED6B21 Pomarańczowy czerwony jasny
2009 DE5307 Pomarańczowy drogowy|2010 D05D28 Pomarańczowy sygnałowy|2011 E26E0E Pomarańczowy głęboki|2012 D5654D Pomarańczowy łososiowy
2013 923E25 Pomarańczowy perłowy|3000 A72920 Czerwień ognista|3001 9B2423 Czerwień sygnałowa|3002 9B2321 Czerwień karminowa
3003 861A22 Czerwień rubinowa|3004 6B1C23 Czerwień purpurowa|3005 59191F Czerwień winna|3007 3E2022 Czerwień czarna|3009 6D342D Czerwień tlenkowa
3011 792423 Czerwień brązowa|3012 C6846D Czerwień beżowa|3013 972E25 Czerwień pomidorowa|3014 CB7375 Róż antyczny|3015 D8A0A6 Róż jasny
3016 A63D2F Czerwień koralowa|3017 CB555D Róż|3018 C73F4A Czerwień truskawkowa|3020 BB1E10 Czerwień drogowa|3022 CF6955 Czerwień łososiowa
3024 FF2D21 Czerwień jaskrawa|3026 FF2A1B Czerwień jaskrawa jasna|3027 AB273C Czerwień malinowa|3028 CC2C24 Czerwień czysta
3031 A63437 Czerwień orientalna|3032 701D23 Czerwień rubinowa perłowa|3033 A53A2D Róż perłowy|4001 816183 Liliowy czerwony
4002 8D3C4B Fioletowy czerwony|4003 C4618C Fioletowy wrzosowy|4004 651E38 Fioletowy bordowy|4005 76689A Liliowy niebieski
4006 903373 Purpurowy drogowy|4007 47243C Fioletowy purpurowy|4008 844C82 Fioletowy sygnałowy|4009 9D8692 Fioletowy pastelowy
4010 BC4077 Telemagenta|4011 6E6387 Fioletowy perłowy|4012 6B6B7F Jeżynowy perłowy|5000 314F6F Niebieski fioletowy
5001 0F4C64 Niebieski zielonkawy|5002 00387B Ultramaryna|5003 1F3855 Niebieski szafirowy|5004 191E28 Niebieski czarny
5005 005387 Niebieski sygnałowy|5007 376B8C Niebieski brylantowy|5008 2B3A44 Niebieski szary|5009 225F78 Niebieski lazurowy
5010 004F7C Niebieski gencjanowy|5011 1A2B3C Niebieski stalowy|5012 0089B6 Niebieski jasny|5013 193153 Niebieski kobaltowy
5014 637D96 Niebieski gołębi|5015 007CB0 Błękit nieba|5017 005B8C Niebieski drogowy|5018 048B8C Niebieski turkusowy
5019 005E83 Niebieski kapri|5020 00414B Niebieski oceaniczny|5021 007577 Niebieski wodny|5022 222D5A Niebieski nocny
5023 42698C Niebieski daleki|5024 6093AC Niebieski pastelowy|5025 21697C Niebieski gencjanowy perłowy|5026 0F3052 Niebieski nocny perłowy
6000 3C7460 Zieleń patynowa|6001 366735 Zieleń szmaragdowa|6002 325928 Zieleń liściasta|6003 50533C Zieleń oliwkowa
6004 024442 Zieleń niebieskawa|6005 114232 Zieleń mchu|6006 3C392E Oliwkowy szary|6007 2C3222 Zieleń butelkowa|6008 37342A Zieleń brązowa
6009 27352A Zieleń jodłowa|6010 4D6F39 Zieleń trawiasta|6011 6B7C59 Zieleń rezedowa|6012 2F3D3A Zieleń czarna|6013 7C765A Zieleń trzcinowa
6014 474135 Oliwkowy żółty|6015 3D3D36 Oliwkowy czarny|6016 00694C Zieleń turkusowa|6017 587F40 Zieleń majowa|6018 61993B Zieleń żółta
6019 B9CEAC Zieleń biaława|6020 37422F Zieleń chromowa|6021 8A9977 Zieleń blada|6022 3A3327 Oliwkowy brązowy|6024 008351 Zieleń drogowa
6025 5E6E3B Zieleń paprociowa|6026 005F4E Zieleń opalowa|6027 7EBAB5 Zieleń jasna|6028 315442 Zieleń sosnowa|6029 006F3D Zieleń miętowa
6032 237F52 Zieleń sygnałowa|6033 46877F Turkus miętowy|6034 7AACAC Turkus pastelowy|6035 194D25 Zieleń perłowa
6036 04574B Zieleń opalowa perłowa|6037 008B29 Zieleń czysta|6038 00B51A Zieleń jaskrawa|7000 7A888E Szary wiewiórkowy
7001 8C969D Szary srebrny|7002 817863 Szary oliwkowy|7003 7A7669 Szary mchu|7004 9B9B9B Szary sygnałowy|7005 6C6E6B Szary mysi
7006 766A5E Szary beżowy|7008 745E3D Szary khaki|7009 5D6058 Szary zielonkawy|7010 585C56 Szary brezentowy|7011 52595D Szary żelazny
7012 575D5E Szary bazaltowy|7013 575044 Szary brązowy|7015 4F5358 Szary łupkowy|7016 383E42 Szary antracytowy|7021 2F3234 Szary czarny
7022 4C4A44 Szary umbra|7023 808076 Szary betonowy|7024 45494E Szary grafitowy|7026 374345 Szary granitowy|7030 928E85 Szary kamienny
7031 5B686D Szary niebieskawy|7032 B5B0A1 Szary kamyczkowy|7033 7F8274 Szary cementowy|7034 92886F Szary żółtawy|7035 C5C7C4 Szary jasny
7036 979392 Szary platynowy|7037 7A7B7A Szary kurzu|7038 B0B0A9 Szary agatowy|7039 6B665E Szary kwarcowy|7040 989EA1 Szary okienny
7042 8E9291 Szary drogowy A|7043 4F5250 Szary drogowy B|7044 B7B3A8 Szary jedwabisty|7045 8D9295 Telegrey 1|7046 7E868A Telegrey 2
7047 C8C8C7 Telegrey 4|7048 817B73 Szary mysi perłowy|8000 89693E Brąz zielonkawy|8001 9D622B Brąz ochrowy|8002 794D3E Brąz sygnałowy
8003 7E4B26 Brąz gliniany|8004 8D4931 Brąz miedziany|8007 70452A Brąz płowy|8008 724A25 Brąz oliwkowy|8011 5A3826 Brąz orzechowy
8012 66332B Brąz czerwony|8014 4A3526 Brąz sepia|8015 5E2F26 Brąz kasztanowy|8016 4C2B20 Brąz mahoniowy|8017 442F29 Brąz czekoladowy
8019 3D3635 Brąz szary|8022 1A1718 Brąz czarny|8023 A45729 Brąz pomarańczowy|8024 795038 Brąz beżowy|8025 755847 Brąz blady
8028 513A2A Brąz ziemisty|8029 7F4031 Brąz miedziany perłowy|9001 E9E0D2 Biały kremowy|9002 D7D5CB Biały szary
9003 ECECE7 Biały sygnałowy|9004 2B2B2C Czarny sygnałowy|9005 0E0E10 Czarny głęboki|9006 A1A1A0 Aluminium białe|9007 878581 Aluminium szare
9010 F1ECE1 Biały czysty|9011 27292B Czarny grafitowy|9016 F1F0EA Biały drogowy|9017 2A292A Czarny drogowy|9018 C8CBC4 Biały papirusowy
9022 858583 Szary perłowy jasny|9023 797B7A Szary perłowy ciemny
"""

RAL = {}
for _wpis in RAL_DANE.replace("\n", "|").split("|"):
    if _wpis.strip():
        _nr, _hex, _nazwa = _wpis.strip().split(" ", 2)
        RAL[_nr] = ("#" + _hex.lower(), _nazwa)

GRUPY_RAL = [
    ("1", "Żółcie i beże"), ("2", "Pomarańcze"), ("3", "Czerwienie"), ("4", "Fiolety"), ("5", "Niebieskie"),
    ("6", "Zielenie"), ("7", "Szarości"), ("8", "Brązy"), ("9", "Biele i czernie"),
]

WZOR_HEX = re.compile(r"hex-[0-9a-f]{6}")


def typ_koloru(kod):
    """'ral', 'wlasny' albo 'standard' (sam kod nie mówi jeszcze, czy kolor standardowy istnieje)."""
    kod = str(kod or "")
    if kod.startswith("ral-"):
        return "ral" if kod[4:] in RAL else None
    if kod.startswith("hex-"):
        return "wlasny" if WZOR_HEX.fullmatch(kod) else None
    return "standard"


def opis_spoza_wzornika(kod):
    """(nazwa, hex) dla koloru RAL lub indywidualnego; None dla innych kodów."""
    typ = typ_koloru(kod)
    if typ == "ral":
        hex_, nazwa = RAL[kod[4:]]
        return f"RAL {kod[4:]} {nazwa}", hex_
    if typ == "wlasny":
        return f"Kolor indywidualny #{kod[4:].upper()}", "#" + kod[4:]
    return None


def katalog_ral():
    return [
        {"nazwa": nazwa, "kolory": [{"kod": f"ral-{nr}", "nr": nr, "nazwa": n, "hex": h}
                                    for nr, (h, n) in RAL.items() if nr.startswith(cyfra)]}
        for cyfra, nazwa in GRUPY_RAL
    ]
