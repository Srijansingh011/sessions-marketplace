import logging
import secrets

from django.conf import settings
from redis.exceptions import RedisError
from rest_framework.throttling import BaseThrottle

from .ratelimit import TokenBucket

logger = logging.getLogger(__name__)


def client_ip(request):
    # Nginx overwrites X-Real-IP with the peer address, so clients cannot spoof it.
    # Where the API can also be reached directly, the trusted proxy proves itself with a secret.
    if settings.PROXY_SECRET:
        sent = request.META.get("HTTP_X_PROXY_SECRET", "")
        if not secrets.compare_digest(sent.encode(), settings.PROXY_SECRET.encode()):
            return "direct"  # one shared allowance for everyone who goes around the proxy
    return request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR", "unknown")


class TokenBucketThrottle(BaseThrottle):
    """Controllers choose a bucket with `throttle_scope`; see settings.RATE_LIMITS."""

    retry_after = None

    def allow_request(self, request, view):
        scope = getattr(view, "throttle_scope", "default")
        user = request.user
        who = f"user:{user.pk}" if user and user.is_authenticated else f"ip:{client_ip(request)}"
        try:
            decision = TokenBucket(*settings.RATE_LIMITS[scope]).take(f"{scope}:{who}")
        except RedisError:
            # Stay available if Redis is down. Nginx still limits each IP at the edge.
            logger.exception("Rate limiter unavailable; allowing request")
            return True
        self.retry_after = decision.retry_after
        return decision.allowed

    def wait(self):
        return self.retry_after
