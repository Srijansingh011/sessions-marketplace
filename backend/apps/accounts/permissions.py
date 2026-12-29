from rest_framework.permissions import IsAuthenticated


class IsCreator(IsAuthenticated):
    message = "Only creators can do this."

    def has_permission(self, request, view):
        # request.user is loaded from the database, so a stale token role has no effect.
        return super().has_permission(request, view) and request.user.is_creator
