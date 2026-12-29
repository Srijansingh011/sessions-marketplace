from django.urls import path

from . import controllers as c

urlpatterns = [
    path("sessions", c.CatalogController.as_view()),
    path("sessions/<int:session_id>", c.SessionDetailController.as_view()),
    path("recommendations", c.RecommendationsController.as_view()),
    path("creator/sessions", c.CreatorSessionsController.as_view()),
    path("creator/sessions/<int:session_id>", c.CreatorSessionController.as_view()),
    path("creator/sessions/<int:session_id>/cover", c.SessionCoverController.as_view()),
    path("creator/sessions/<int:session_id>/cancel", c.CancelSessionController.as_view()),
]
