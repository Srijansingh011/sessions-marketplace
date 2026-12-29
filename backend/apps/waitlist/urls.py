from django.urls import path

from . import controllers as c

urlpatterns = [
    path("waitlist", c.WaitlistController.as_view()),
    path("waitlist/<int:session_id>", c.LeaveWaitlistController.as_view()),
]
