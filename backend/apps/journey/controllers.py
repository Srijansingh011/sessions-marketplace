from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.serializers import BookingSerializer
from apps.catalog.controllers import paginated

from .serializers import (
    FavouriteSerializer,
    JourneySerializer,
    PeriodSerializer,
    PublicReviewSerializer,
    ReflectionWriteSerializer,
    ReviewWriteSerializer,
)
from .services import AfterSessionService, FavouriteService, JourneyService, ReviewService


class JourneyController(APIView):
    def get(self, request):
        period = PeriodSerializer(data=request.query_params)
        period.is_valid(raise_exception=True)
        journey = JourneyService().period(request.user, **period.validated_data)
        return Response(JourneySerializer(journey).data)


class ReviewController(APIView):
    def put(self, request, booking_id):
        data = ReviewWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        booking = AfterSessionService().review(request.user, booking_id, **data.validated_data)
        return Response(BookingSerializer(booking).data)

    def delete(self, request, booking_id):
        booking = AfterSessionService().remove_review(request.user, booking_id)
        return Response(BookingSerializer(booking).data)


class ReflectionController(APIView):
    def put(self, request, booking_id):
        data = ReflectionWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        booking = AfterSessionService().reflect(request.user, booking_id, **data.validated_data)
        return Response(BookingSerializer(booking).data)


class CreatorReviewsController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, creator_id):
        service = ReviewService()
        response = paginated(request, service.for_creator(creator_id), PublicReviewSerializer)
        response.data["summary"] = service.summary(creator_id)
        return response


class FavouritesController(APIView):
    def get(self, request):
        creators = FavouriteService().list(request.user)
        return Response(FavouriteSerializer(creators, many=True).data)


class FavouriteController(APIView):
    def put(self, request, creator_id):
        FavouriteService().add(request.user, creator_id)
        return Response(status=204)

    def delete(self, request, creator_id):
        FavouriteService().remove(request.user, creator_id)
        return Response(status=204)
