from django import forms

from .models import PobranieChecklisty, Zapytanie

ZGODA_RODO = (
    "Zgadzam się na przetwarzanie moich danych w celu przygotowania oferty. "
    "Wizualizacja jest poglądowa, a cena orientacyjna nie stanowi oferty handlowej."
)


class ZapytanieForm(forms.ModelForm):
    zgoda = forms.BooleanField(label=ZGODA_RODO, error_messages={"required": "Ta zgoda jest potrzebna, aby odpowiedzieć na zapytanie."})
    # Pułapka na boty: prawdziwi użytkownicy nie widzą tego pola
    strona = forms.CharField(required=False)

    class Meta:
        model = Zapytanie
        fields = ["imie", "email", "telefon", "miejscowosc", "montaz", "wiadomosc"]

    def clean_strona(self):
        if self.cleaned_data.get("strona"):
            raise forms.ValidationError("Spam.")
        return ""


class ChecklistaForm(forms.ModelForm):
    zgoda_rodo = forms.BooleanField(
        label="Zgadzam się na przetwarzanie adresu e-mail w celu wysłania checklisty.",
        error_messages={"required": "Zaznacz zgodę, aby pobrać checklistę."},
    )
    strona = forms.CharField(required=False)

    class Meta:
        model = PobranieChecklisty
        fields = ["email", "firma", "zgoda_kontakt"]
        labels = {"zgoda_kontakt": "Możecie się ze mną skontaktować w sprawie wdrożenia konfiguratora."}

    def clean_strona(self):
        if self.cleaned_data.get("strona"):
            raise forms.ValidationError("Spam.")
        return ""
