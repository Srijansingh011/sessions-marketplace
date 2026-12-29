from django.utils import timezone

from apps.catalog.models import Session
from apps.core.exceptions import Conflict, Forbidden, NotFound


def check_open_to(session, user):
    """Whether this person may take a seat, or a place in line, in this session at all."""
    if session is None or session.status == Session.Status.DRAFT:
        raise NotFound("This session does not exist.")
    if session.status == Session.Status.CANCELLED:
        raise Conflict("This session was cancelled.", "session_cancelled")
    if session.starts_at <= timezone.now():
        raise Conflict("This session has already started.", "already_started")
    if session.creator_id == user.pk:
        raise Forbidden("You can't book your own session.", "own_session")
