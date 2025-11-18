from django.contrib import admin

from .models import City, Category, Event, Schedule, Booking, Seat, SeatType


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    """
    Настройки для модели City в админ-панели.
    """

    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """
    Настройки для модели Category в админ-панели.
    """

    list_display = ("name",)
    search_fields = ("name",)


class ScheduleInline(admin.TabularInline):
    """
    Инлайновая модель для Schedule.
    Позволяет редактировать расписание прямо на странице мероприятия.
    """

    model = Schedule
    # Количество пустых форм для добавления новых сеансов
    extra = 1
    # Поля для отображения
    fields = ("start_at", "end_at")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """
    Настройки для модели Event в админ-панели.
    """

    list_display = ("title", "city", "address")
    list_filter = (
        "city",
        "category",
    )
    search_fields = ("title", "description", "address")
    inlines = [ScheduleInline]

    # Группируем поля для более удобного редактирования
    # fieldsets = (
    #     (None, {"fields": ("title", "description", "city", "address")}),
    #     ("Категории и контакты", {"fields": ("category", "contacts")}),
    #     ("Медиа", {"fields": ("image",)}),
    # )


@admin.register(SeatType)
class SeatTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "description"]


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ["schedule", "seat_type", "row", "number", "price", "is_available"]
    list_filter = ["seat_type", "is_available", "schedule__event"]
    search_fields = ["schedule__event__title"]

    actions = ["make_available", "make_unavailable"]

    def make_available(self, request, queryset):
        queryset.update(is_available=True)

    make_available.short_description = "Сделать доступными"

    def make_unavailable(self, request, queryset):
        queryset.update(is_available=False)

    make_unavailable.short_description = "Сделать недоступными"


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "seat", "status", "created_at", "expires_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["user__username", "seat__schedule__event__title"]
    readonly_fields = ["created_at"]

    actions = ["confirm_bookings", "cancel_bookings"]

    def confirm_bookings(self, request, queryset):
        queryset.update(status="confirmed")

    confirm_bookings.short_description = "Подтвердить бронирования"

    def cancel_bookings(self, request, queryset):
        for booking in queryset:
            booking.status = "cancelled"
            booking.seat.is_available = True
            booking.seat.save()
            booking.save()

    cancel_bookings.short_description = "Отменить бронирования"
