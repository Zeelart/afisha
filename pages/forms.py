from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import City, Seat, Schedule, SeatType


class CitySelectForm(forms.Form):
    city = forms.ModelChoiceField(
        queryset=City.objects.all(),
        empty_label="Города",
        required=False,
        label="Ваш город: ",
        widget=forms.Select(attrs={"onchange": "this.form.submit"}),
    )


class MyLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs.update(
            {
                "class": "auth-form__input",
            }
        )
        self.fields["password"].widget.attrs.update(
            {
                "class": "auth-form__input",
            }
        )


class UserRegisterForm(UserCreationForm):
    """Форма регистрации пользователя"""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={"class": "auth-form__input", "placeholder": "Email"}
        ),
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]
        widgets = {
            "username": forms.TextInput(
                attrs={"class": "auth-form__input", "placeholder": "Имя пользователя"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {"class": "auth-form__input", "placeholder": "Пароль"}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "auth-form__input", "placeholder": "Подтверждение пароля"}
        )

        # Убираем help_text для чистоты интерфейса
        self.fields["username"].help_text = ""
        self.fields["password1"].help_text = ""
        self.fields["password2"].help_text = ""

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class BookingForm(forms.Form):
    """Форма выбора расписания и типа места для бронирования"""

    schedule = forms.ModelChoiceField(
        queryset=Schedule.objects.none(),
        label="Выберите дату и время",
        widget=forms.Select(
            attrs={"class": "booking-form__select", "id": "id_schedule"}
        ),
        empty_label="Выберите дату",
    )

    seat_type = forms.ModelChoiceField(
        queryset=SeatType.objects.none(),
        label="Категория места",
        widget=forms.Select(
            attrs={"class": "booking-form__select", "id": "id_seat_type"}
        ),
        required=False,
        empty_label="Выберите категорию",
    )

    quantity = forms.IntegerField(
        label="Количество билетов",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(
            attrs={"class": "quantity-selector__input", "id": "id_quantity"}
        ),
    )

    def __init__(self, event=None, schedule_id=None, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Фильтруем расписания по событию
        if event:
            self.fields["schedule"].queryset = Schedule.objects.filter(
                event=event, start_at__gte=timezone.now()
            ).order_by("start_at")

            # Если есть выбранное расписание
            if schedule_id:
                try:
                    selected_schedule = Schedule.objects.get(
                        id=schedule_id, event=event
                    )
                    self.fields["schedule"].initial = selected_schedule

                    # Получаем доступные типы мест для этого расписания
                    available_seat_types = SeatType.objects.filter(
                        seat__schedule=selected_schedule, seat__is_available=True
                    ).distinct()

                    self.fields["seat_type"].queryset = available_seat_types

                    # Убираем empty_label если есть типы
                    if available_seat_types.exists():
                        self.fields["seat_type"].empty_label = "Выберите категорию"

                except Schedule.DoesNotExist:
                    pass

    def get_available_seats(self):
        """Получить доступные места для выбранного расписания и типа"""
        if not self.is_valid():
            return Seat.objects.none()

        schedule = self.cleaned_data.get("schedule")
        seat_type = self.cleaned_data.get("seat_type")

        if schedule and seat_type:
            return Seat.objects.filter(
                schedule=schedule, seat_type=seat_type, is_available=True
            ).order_by("row", "number")

        return Seat.objects.none()

    def get_total_price(self):
        """Рассчитать общую стоимость"""
        seats = self.get_available_seats()
        quantity = self.cleaned_data.get("quantity", 1)

        if seats.exists():
            price_per_seat = seats.first().price
            return price_per_seat * quantity

        return 0


class SeatSelectionForm(forms.Form):
    """Форма выбора конкретных мест"""

    seats = forms.ModelMultipleChoiceField(
        queryset=Seat.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={"class": "seat-checkbox"}),
        label="Выберите места",
    )

    def __init__(self, schedule=None, seat_type=None, quantity=1, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if schedule and seat_type:
            self.fields["seats"].queryset = Seat.objects.filter(
                schedule=schedule, seat_type=seat_type, is_available=True
            ).order_by("row", "number")[:quantity]

    def clean_seats(self):
        """Валидация выбранных мест"""
        seats = self.cleaned_data.get("seats")

        if not seats:
            raise forms.ValidationError("Необходимо выбрать хотя бы одно место")

        # Проверяем, что все места доступны
        for seat in seats:
            if not seat.is_available:
                raise forms.ValidationError(f"Место {seat} уже забронировано")

        return seats
