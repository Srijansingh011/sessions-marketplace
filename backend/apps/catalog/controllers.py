from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsCreator
from apps.core.pagination import PagePagination

from .serializers import (
    CatalogQuerySerializer,
    CreatorSessionSerializer,
    SessionSerializer,
    SessionWriteSerializer,
)
from .services import CatalogService, RecommendationService, SessionService


def paginated(request, queryset, serializer):
    paginator = PagePagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(serializer(page, many=True).data)


class CatalogController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        query = CatalogQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        return paginated(
            request, CatalogService().search(**query.validated_data), SessionSerializer
        )


class SessionDetailController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, session_id):
        return Response(SessionSerializer(CatalogService().get(session_id)).data)


class RecommendationsController(APIView):
    def get(self, request):
        picks = RecommendationService().for_user(request.user)
        return Response(
            [{"reason": reason, "session": SessionSerializer(s).data} for s, reason in picks]
        )


class CreatorSessionsController(APIView):
    permission_classes = [IsCreator]

    def get(self, request):
        return paginated(request, SessionService().list(request.user), CreatorSessionSerializer)

    def post(self, request):
        data = SessionWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        session = SessionService().create(request.user, **data.validated_data)
        return Response(CreatorSessionSerializer(session).data, status=201)


class CreatorSessionController(APIView):
    permission_classes = [IsCreator]

    def get(self, request, session_id):
        session = SessionService().get(request.user, session_id)
        return Response(CreatorSessionSerializer(session).data)

    def patch(self, request, session_id):
        data = SessionWriteSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        session = SessionService().update(request.user, session_id, **data.validated_data)
        return Response(CreatorSessionSerializer(session).data)

    def delete(self, request, session_id):
        SessionService().delete(request.user, session_id)
        return Response(status=204)


class SessionCoverController(APIView):
    permission_classes = [IsCreator]
    parser_classes = [MultiPartParser]
    throttle_scope = "upload"

    def post(self, request, session_id):
        session = SessionService().set_cover(request.user, session_id, request.FILES.get("image"))
        return Response(CreatorSessionSerializer(session).data)


class CancelSessionController(APIView):
    permission_classes = [IsCreator]
    throttle_scope = "booking"

    def post(self, request, session_id):
        session = SessionService().cancel(request.user, session_id)
        return Response(CreatorSessionSerializer(session).data)
