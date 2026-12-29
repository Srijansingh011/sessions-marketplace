from django.urls import path

from . import controllers as c

urlpatterns = [
    path("journey", c.JourneyController.as_view()),
    path("bookings/<int:booking_id>/review", c.ReviewController.as_view()),
    path("bookings/<int:booking_id>/reflection", c.ReflectionController.as_view()),
    path("creators/<int:creator_id>/reviews", c.CreatorReviewsController.as_view()),
    path("favourites", c.FavouritesController.as_view()),
    path("favourites/<int:creator_id>", c.FavouriteController.as_view()),
]
