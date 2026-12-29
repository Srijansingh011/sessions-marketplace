from django.utils import timezone

from .models import Notification


class NotificationRepository:
    def create(self, **fields):
        return Notification.objects.create(**fields)

    def by_id(self, pk):
        return Notification.objects.select_related("user").filter(pk=pk).first()

    def recent(self, user, limit=20):
        return Notification.objects.filter(user=user)[:limit]

    def unread_count(self, user):
        return Notification.objects.filter(user=user, read_at=None).count()

    def mark_read(self, user, up_to):
        """Only what the person has seen: newer ones may have arrived meanwhile."""
        Notification.objects.filter(user=user, read_at=None, pk__lte=up_to).update(
            read_at=timezone.now()
        )
