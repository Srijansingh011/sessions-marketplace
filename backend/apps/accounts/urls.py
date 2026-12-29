from django.urls import path

from . import controllers as c

urlpatterns = [
    path("auth/options", c.AuthOptionsController.as_view()),
    path("auth/demo", c.DemoLoginController.as_view()),
    path("auth/refresh", c.RefreshController.as_view()),
    path("auth/logout", c.LogoutController.as_view()),
    path("auth/<slug:provider>/start", c.OAuthStartController.as_view()),
    path("auth/<slug:provider>/callback", c.OAuthCallbackController.as_view()),
    path("me", c.MeController.as_view()),
    path("me/avatar", c.AvatarController.as_view()),
    path("me/become-creator", c.BecomeCreatorController.as_view()),
]
