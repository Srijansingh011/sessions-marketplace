from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import MarkReadSerializer, NotificationSerializer
from .services import NotificationService


class NotificationsController(APIView):
    def get(self, request):
        recent, unread = NotificationService().feed(request.user)
        return Response(
            {"unread": unread, "results": NotificationSerializer(recent, many=True).data}
        )


class MarkReadController(APIView):
    def post(self, request):
        data = MarkReadSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        NotificationService().mark_read(request.user, data.validated_data["up_to"])
        return Response(status=204)
