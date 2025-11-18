from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import logout, login, authenticate
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.generic import TemplateView, DetailView

from .forms import CitySelectForm, UserRegisterForm, MyLoginForm, BookingForm
from .models import City, Category, Event, Schedule, Seat, Booking, SeatType


class CitySelectionMixin:
    """Миксин для обработки выбора города"""

    @staticmethod
    def get_cities_queryset():
        return City.objects.all()

    def handle_city_selection(self):
        cities = self.get_cities_queryset()

        # Обработка формы выбора города
        if "city" in self.request.GET:
            form = CitySelectForm(self.request.GET)
            if form.is_valid():
                selected_city = form.cleaned_data.get("city")
                if selected_city:
                    self.request.session["selected_city_id"] = selected_city.id
                else:
                    self.request.session.pop("selected_city_id", None)

        # Установка города по умолчанию
        selected_city_id = self.request.session.get("selected_city_id")
        if not selected_city_id and cities.exists():
            random_city = cities.order_by("?").first()
            if random_city:
                self.request.session["selected_city_id"] = random_city.id

        return cities

    def get_selected_city(self):
        selected_city_id = self.request.session.get("selected_city_id")
        if selected_city_id:
            try:
                return City.objects.get(id=selected_city_id)
            except City.DoesNotExist:
                return None
        return None

    def get_city_filtered_events(self, base_queryset=None):
        """Возвращает события, отфильтрованные по выбранному городу"""
        selected_city = self.get_selected_city()

        if base_queryset is None:
            base_queryset = Event.objects.all()

        if selected_city:
            # Предполагаем, что у Event есть поле city (ForeignKey на City)
            return base_queryset.filter(city=selected_city)
        else:
            # Если город не выбран, возвращаем все события
            return base_queryset


class IndexView(TemplateView, CitySelectionMixin):
    template_name = "index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cities = self.handle_city_selection()
        categories = Category.objects.all()

        selected_city = self.get_selected_city()
        events = Event.objects.all().order_by("?")
        filtered_events = (
            self.get_city_filtered_events(events)
            .prefetch_related("category")
            .order_by("?")
        )
        grouped_events = {}

        for event in filtered_events:
            category = event.category
            if category not in grouped_events:
                grouped_events[category] = []
            grouped_events[category].append(event)

        context.update(
            {
                "events": filtered_events,
                "cities": cities,
                "categories": categories,
                "selected_city": selected_city,
                "grouped_events": grouped_events,
            }
        )

        return context


class CategoryView(DetailView, CitySelectionMixin):
    queryset = Category.objects.all()
    context_object_name = "category"
    template_name = "category.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        cities = self.handle_city_selection()
        selected_city = self.get_selected_city()

        category_events = Event.objects.filter(category=self.object, city=selected_city)
        filtered_events = self.get_city_filtered_events(category_events)

        context.update(
            {
                "cities": cities,
                "categories": Category.objects.all(),
                "selected_city": selected_city,
                "events": filtered_events,
                "active_category_id": self.object.id,
                "show_description": True if self.object.description else False,
            }
        )

        return context


class EventDetailView(DetailView, CitySelectionMixin):
    model = Event
    template_name = "event_detail.html"
    context_object_name = "event"
    pk_url_kwarg = "event_id"

    def get_queryset(self):
        selected_city = self.get_selected_city()
        if selected_city:
            return Event.objects.filter(city=selected_city)
        return Event.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        cities = self.handle_city_selection()
        selected_city = self.get_selected_city()

        # Получаем параметры из GET
        schedule_id = self.request.GET.get("schedule")
        seat_type_id = self.request.GET.get("seat_type")

        # Создаем форму бронирования
        booking_form = BookingForm(
            event=self.object,
            schedule_id=schedule_id,
            data=self.request.GET if schedule_id else None,
        )

        # Дополнительная информация о доступных местах
        seats_info = {}
        selected_schedule = None
        selected_seat_type = None

        if schedule_id:
            try:
                selected_schedule = Schedule.objects.get(
                    id=schedule_id, event=self.object
                )

                # Если выбран тип места
                if seat_type_id:
                    try:
                        selected_seat_type = SeatType.objects.get(id=seat_type_id)

                        available_seats = Seat.objects.filter(
                            schedule=selected_schedule,
                            seat_type=selected_seat_type,
                            is_available=True,
                        ).order_by("row", "number")

                        seats_info = {
                            "available_count": available_seats.count(),
                            "price": (
                                available_seats.first().price
                                if available_seats.exists()
                                else 0
                            ),
                            "seats": available_seats[:10],  # Показываем первые 10 мест
                        }
                    except SeatType.DoesNotExist:
                        pass
                else:
                    # Показываем доступные типы мест для выбранного расписания
                    available_seat_types = SeatType.objects.filter(
                        seat__schedule=selected_schedule, seat__is_available=True
                    ).distinct()

                    seats_info = {"available_types": available_seat_types}

            except Schedule.DoesNotExist:
                pass

        context.update(
            {
                "cities": cities,
                "categories": Category.objects.all(),
                "selected_city": selected_city,
                "active_category_id": self.object.category.id,
                "schedule": Schedule.objects.filter(event=self.object).all(),
                "booking_form": booking_form,
                "seats_info": seats_info,
                "selected_schedule_id": schedule_id,
                "selected_seat_type_id": seat_type_id,
                "selected_schedule": selected_schedule,
                "selected_seat_type": selected_seat_type,
            }
        )

        return context


def login_view(request):
    """Вход в систему"""
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = MyLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Добро пожаловать, {username}!")
                return redirect("index")
        else:
            messages.error(request, "Неверное имя пользователя или пароль")
    else:
        form = MyLoginForm()

    return render(request, "auth/login.html", {"form": form})


def register_view(request):
    """Регистрация нового пользователя"""
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get("username")
            messages.success(request, f"Аккаунт {username} успешно создан!")
            login(request, user)
            return redirect("index")
    else:
        form = UserRegisterForm()

    return render(request, "auth/register.html", {"form": form})


def logout_view(request):
    """Выход из системы"""
    logout(request)
    messages.info(request, "Вы вышли из системы")
    return redirect("login")


@login_required
def book_seats(request, event_id):
    """Бронирование мест"""
    event = get_object_or_404(Event, id=event_id)

    if request.method == "POST":
        # Получаем данные из POST
        schedule_id = request.POST.get("schedule")
        seat_type_id = request.POST.get("seat_type")
        quantity = request.POST.get("quantity")

        # Проверяем наличие всех данных
        if not schedule_id or not seat_type_id or not quantity:
            messages.error(request, "Пожалуйста, заполните все поля формы")
            return redirect("event-detail", event_id=event_id)

        try:
            schedule = Schedule.objects.get(id=schedule_id, event=event)
            seat_type = SeatType.objects.get(id=seat_type_id)
            quantity = int(quantity)

            if quantity < 1:
                messages.error(request, "Количество билетов должно быть больше 0")
                return redirect("event-detail", event_id=event_id)

        except (Schedule.DoesNotExist, SeatType.DoesNotExist, ValueError):
            messages.error(request, "Неверные данные формы")
            return redirect("event-detail", event_id=event_id)

        # Получаем доступные места
        available_seats = Seat.objects.filter(
            schedule=schedule, seat_type=seat_type, is_available=True
        ).order_by("row", "number")[:quantity]

        if available_seats.count() < quantity:
            messages.error(
                request,
                f"Недостаточно свободных мест. Доступно: {available_seats.count()}",
            )
            return redirect("event-detail", event_id=event_id)

        # Создаем брони
        bookings_created = []
        expires_at = timezone.now() + timedelta(minutes=15)

        for seat in available_seats:
            booking = Booking.objects.create(
                user=request.user, seat=seat, status="pending", expires_at=expires_at
            )
            seat.is_available = False
            seat.save()
            bookings_created.append(booking)

        messages.success(
            request,
            f"Забронировано {len(bookings_created)} мест! У вас есть 15 минут для оплаты.",
        )

        # Перенаправляем на первое бронирование
        if bookings_created:
            return redirect("index")

    return redirect("event-detail", event_id=event_id)


@login_required
def confirm_booking(request, booking_id):
    """Подтверждение бронирования (имитация оплаты)"""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if booking.status != "pending":
        messages.error(request, "Эта бронь уже обработана")
        return redirect("index", booking_id=booking.id)

    if booking.expires_at < timezone.now():
        messages.error(request, "Время бронирования истекло")
        return redirect("index", booking_id=booking.id)

    # Подтверждаем все связанные брони
    related_bookings = Booking.objects.filter(
        user=request.user,
        seat__schedule=booking.seat.schedule,
        expires_at=booking.expires_at,
        status="pending",
    )

    related_bookings.update(status="confirmed")

    messages.success(
        request,
        f"Бронирование подтверждено! {related_bookings.count()} билетов отправлено на вашу почту.",
    )
    return redirect("index")


@login_required
def cancel_booking(request, booking_id):
    """Отмена бронирования"""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if booking.status == "confirmed":
        messages.error(request, "Подтвержденную бронь нельзя отменить через сайт")
        return redirect("index", booking_id=booking.id)

    # Отменяем все связанные брони
    related_bookings = Booking.objects.filter(
        user=request.user,
        seat__schedule=booking.seat.schedule,
        expires_at=booking.expires_at,
    )

    for b in related_bookings:
        b.status = "cancelled"
        b.seat.is_available = True
        b.seat.save()
        b.save()

    messages.info(request, f"Отменено {related_bookings.count()} бронирований")
    return redirect("index")
