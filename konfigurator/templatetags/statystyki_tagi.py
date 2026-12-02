from django import template

from ..statystyki import Okres, _zalegle
from django.utils import timezone

register = template.Library()


@register.simple_tag
def skrot_statystyk():
    """Kilka liczb z ostatnich 7 dni na stronę główną panelu."""
    teraz = timezone.now()
    w = Okres(teraz - timezone.timedelta(days=7), teraz).wskazniki()
    w["zalegle"] = _zalegle()
    return w
