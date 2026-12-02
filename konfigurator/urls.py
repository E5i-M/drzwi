from django.urls import path

from . import analityka, views

urlpatterns = [
    path("", views.konfigurator, name="konfigurator"),
    path("wycena/", views.wycena, name="wycena"),
    path("zapytanie/", views.wyslij_zapytanie, name="wyslij_zapytanie"),
    path("zapytanie/<uuid:token>/", views.dziekujemy, name="dziekujemy"),
    path("zdarzenie/", analityka.zdarzenie, name="zdarzenie"),
    path("checklista/", views.checklista, name="checklista"),
    path("checklista/pobierz/", views.checklista_pobierz, name="checklista_pobierz"),
]
