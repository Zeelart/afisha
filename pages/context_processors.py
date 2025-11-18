
from django.http import HttpRequest
from .forms import CitySelectForm


def city_selector_form(request: HttpRequest):
    selected_city_id = request.session.get("selected_city_id")
    form = CitySelectForm(initial={'city': selected_city_id})

    return {"city_form": form}


