from django.contrib.auth.models import User
from django.db import models


class City(models.Model):
    name = models.CharField(
        verbose_name="Название", null=False, blank=False, unique=True
    )

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(
        verbose_name="Название", null=False, blank=False, unique=True
    )
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name


class Event(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, null=False, blank=False)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, null=False, blank=False
    )
    title = models.CharField(
        verbose_name="Заголовок", null=False, blank=False, max_length=128
    )
    description = models.TextField(
        verbose_name="Описание", null=False, blank=False, unique=True
    )
    address = models.CharField(
        verbose_name="Адрес", null=False, blank=False, max_length=128
    )
    contacts = models.CharField(
        verbose_name="Контакты", null=False, blank=False, max_length=12
    )
    image = models.ImageField(null=True, blank=True, upload_to="images/")

    age_limit = models.IntegerField(null=True, blank=True)

    duration = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.title

    @property
    def price_from(self):

        return "Значение"


class Schedule(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    start_at = models.DateTimeField(verbose_name="Время начала")
    end_at = models.DateTimeField(verbose_name="Время окончания")

    def __str__(self):
        return f"{self.event.title} {self.start_at}-{self.end_at}"


class SeatType(models.Model):
    """Типы мест (VIP, Обычное, Партер и т.д.)"""

    name = models.CharField(verbose_name="Название", max_length=64)
    description = models.TextField(verbose_name="Описание", blank=True, null=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Тип места"
        verbose_name_plural = "Типы мест"


class Seat(models.Model):
    """Места для конкретного расписания"""

    schedule = models.ForeignKey(
        Schedule, on_delete=models.CASCADE, related_name="seats"
    )
    seat_type = models.ForeignKey(SeatType, on_delete=models.CASCADE)
    row = models.IntegerField(verbose_name="Ряд")
    number = models.IntegerField(verbose_name="Место")
    price = models.DecimalField(verbose_name="Цена", max_digits=10, decimal_places=2)
    is_available = models.BooleanField(verbose_name="Доступно", default=True)

    def __str__(self):
        return f"Ряд {self.row}, Место {self.number} ({self.seat_type.name})"

    class Meta:
        verbose_name = "Место"
        verbose_name_plural = "Места"
        unique_together = ["schedule", "row", "number"]


class Booking(models.Model):
    """Бронирование"""

    STATUS_CHOICES = [
        ("pending", "Ожидает оплаты"),
        ("confirmed", "Подтверждено"),
        ("cancelled", "Отменено"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings")
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(verbose_name="Истекает")

    def __str__(self):
        return f"Бронь #{self.id} - {self.user.username}"

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
