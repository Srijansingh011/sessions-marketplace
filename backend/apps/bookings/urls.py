from django.urls import path

from . import controllers as c

urlpatterns = [
    path("bookings", c.BookingsController.as_view()),
    path("bookings/<int:booking_id>", c.BookingController.as_view()),
    path("bookings/<int:booking_id>/cancel", c.CancelBookingController.as_view()),
    path("creator/bookings", c.CreatorBookingsController.as_view()),
    path("creator/overview", c.CreatorOverviewController.as_view()),
]
