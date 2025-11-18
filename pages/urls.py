from django.urls import path

from .views import (
    IndexView,
    CategoryView,
    EventDetailView,
    login_view,
    logout_view,
    register_view,
    confirm_booking,
    book_seats,
    cancel_booking,
)

urlpatterns = [
    path("", IndexView.as_view(), name="index"),
    path("category/<int:pk>", CategoryView.as_view(), name="category-view"),
    path("event/<int:event_id>", EventDetailView.as_view(), name="event-detail"),
    path("event/<int:event_id>/book/", book_seats, name="book_seats"),
    path("booking/<int:booking_id>/confirm/", confirm_booking, name="confirm_booking"),
    path("booking/<int:booking_id>/cancel/", cancel_booking, name="cancel_booking"),
    path("login/", login_view, name="login"),
    path("register/", register_view, name="register"),
    path("logout/", logout_view, name="logout"),
]
