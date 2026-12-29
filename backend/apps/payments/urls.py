from django.urls import path

from . import controllers as c

urlpatterns = [
    path("bookings/<int:booking_id>/checkout", c.CheckoutController.as_view()),
    path("payments/verify", c.VerifyPaymentController.as_view()),
    path("payments/webhook", c.WebhookController.as_view()),
]
