from django.urls import path

from . import controllers as c

urlpatterns = [
    path("notifications", c.NotificationsController.as_view()),
    path("notifications/read", c.MarkReadController.as_view()),
]
