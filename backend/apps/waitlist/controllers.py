from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.serializers import BookingCreateSerializer

from .serializers import WaitlistEntrySerializer
from .services import WaitlistService


class WaitlistController(APIView):
    @property
    def throttle_scope(self):
        return "booking" if self.request.method == "POST" else "default"

    def get(self, request):
        return Response(WaitlistEntrySerializer(WaitlistService().list(request.user), many=True).data)

    def post(self, request):
        data = BookingCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        entry = WaitlistService().join(request.user, data.validated_data["session_id"])
        return Response(WaitlistEntrySerializer(entry).data, status=201)


class LeaveWaitlistController(APIView):
    throttle_scope = "booking"

    def delete(self, request, session_id):
        WaitlistService().leave(request.user, session_id)
        return Response(status=204)
