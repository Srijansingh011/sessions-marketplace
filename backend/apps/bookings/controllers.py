from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsCreator
from apps.catalog.controllers import paginated

from .serializers import (
    BookingCreateSerializer,
    BookingQuerySerializer,
    BookingSerializer,
    CreatorBookingQuerySerializer,
    CreatorBookingSerializer,
)
from .services import BookingService, CreatorBookingService


class BookingsController(APIView):
    @property
    def throttle_scope(self):
        return "booking" if self.request.method == "POST" else "default"

    def get(self, request):
        query = BookingQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        bookings = BookingService().list(request.user, query.validated_data["scope"])
        return paginated(request, bookings, BookingSerializer)

    def post(self, request):
        data = BookingCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        booking = BookingService().book(request.user, data.validated_data["session_id"])
        return Response(BookingSerializer(booking).data, status=201)


class BookingController(APIView):
    def get(self, request, booking_id):
        return Response(BookingSerializer(BookingService().get(request.user, booking_id)).data)


class CancelBookingController(APIView):
    throttle_scope = "booking"

    def post(self, request, booking_id):
        booking = BookingService().cancel(request.user, booking_id)
        return Response(BookingSerializer(booking).data)


class CreatorBookingsController(APIView):
    permission_classes = [IsCreator]

    def get(self, request):
        query = CreatorBookingQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        bookings = CreatorBookingService().list(request.user, query.validated_data.get("session"))
        return paginated(request, bookings, CreatorBookingSerializer)


class CreatorOverviewController(APIView):
    permission_classes = [IsCreator]

    def get(self, request):
        return Response(CreatorBookingService().overview(request.user))
