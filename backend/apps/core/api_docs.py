"""The API reference in one place, so controllers stay free of documentation.

`DocumentedSchema` looks up each endpoint here. Served at /api/docs and /api/schema.
A test fails when an endpoint is missing from this table.
"""

from dataclasses import dataclass, field

from drf_spectacular.openapi import AutoSchema
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers as s

from apps.accounts import serializers as accounts
from apps.bookings import serializers as bookings
from apps.catalog import serializers as catalog
from apps.journey import serializers as journey
from apps.notifications import serializers as notifications
from apps.payments import serializers as payments
from apps.waitlist import serializers as waitlist


@dataclass
class Op:
    tag: str
    summary: str
    response: object = None  # None means an empty answer, 204
    request: object = None
    query: list = field(default_factory=list)
    status: int = 200
    detail: str = ""


def shape(name, **fields):
    return inline_serializer(name, fields)


def page(serializer, **extra):
    return shape(
        serializer.__name__.replace("Serializer", "") + "Page",
        count=s.IntegerField(),
        next=s.URLField(allow_null=True),
        previous=s.URLField(allow_null=True),
        results=serializer(many=True),
        **extra,
    )


PAGE = shape("PageQuery", page=s.IntegerField(default=1), page_size=s.IntegerField(default=12))
IMAGE = shape("ImageUpload", image=s.ImageField(help_text="JPEG, PNG or WebP, up to 5 MB"))
STATUS = shape("Status", status=s.CharField())
SIGNED_IN = shape("SignedIn", access=s.CharField(), user=accounts.MeSerializer())
ERROR = shape(
    "Error",
    error=shape(
        "ErrorDetail",
        code=s.CharField(),
        message=s.CharField(),
        fields=s.DictField(required=False),
    ),
)

AUTH, PROFILE = "Sign-in", "Profile"
CATALOG, CREATOR = "Catalog", "Creator tools"
BOOKINGS, PAYMENTS, WAITLIST = "Bookings", "Payments", "Waitlist"
JOURNEY, NEWS, SYSTEM = "After a session", "Notifications", "System"

OPERATIONS = {
    "GET /api/health": Op(SYSTEM, "Is the API up?", STATUS),
    # Sign-in
    "GET /api/auth/options": Op(
        AUTH,
        "Which ways to sign in are switched on",
        shape("SignInOptions", providers=s.ListField(child=s.CharField()), demo=s.BooleanField()),
    ),
    "POST /api/auth/demo": Op(
        AUTH, "Sign in to a demo account", SIGNED_IN, accounts.DemoLoginSerializer,
        detail="Works only while ENABLE_DEMO_LOGIN is true. Copy `access` into Authorize to try "
        "the endpoints that need sign-in.",
    ),
    "POST /api/auth/refresh": Op(
        AUTH, "Get a new access token", SIGNED_IN,
        detail="Uses the HttpOnly refresh cookie, which is replaced on every call.",
    ),
    "POST /api/auth/logout": Op(AUTH, "Sign out and revoke the refresh token"),
    "POST /api/auth/{provider}/start": Op(
        AUTH, "Start Google or GitHub sign-in", shape("OAuthStart", authorize_url=s.URLField())
    ),
    "POST /api/auth/{provider}/callback": Op(
        AUTH, "Finish Google or GitHub sign-in", SIGNED_IN, accounts.OAuthCallbackSerializer
    ),
    # Profile
    "GET /api/me": Op(PROFILE, "Your profile", accounts.MeSerializer),
    "PATCH /api/me": Op(
        PROFILE, "Update your profile", accounts.MeSerializer, accounts.ProfileUpdateSerializer
    ),
    "POST /api/me/avatar": Op(PROFILE, "Upload your photo", accounts.MeSerializer, IMAGE),
    "POST /api/me/become-creator": Op(
        PROFILE, "Switch to the creator role", accounts.MeSerializer
    ),
    # Catalog
    "GET /api/sessions": Op(
        CATALOG, "Search upcoming sessions", page(catalog.SessionSerializer),
        query=[catalog.CatalogQuerySerializer, PAGE],
        detail="`prahar` is one of the eight three-hour watches of the day, counted from 6 am in `tz`.",
    ),
    "GET /api/sessions/{session_id}": Op(CATALOG, "One session", catalog.SessionSerializer),
    "GET /api/recommendations": Op(
        CATALOG,
        "Up to three sessions picked for you, each with its reason",
        inline_serializer(
            "Recommendation",
            {"reason": s.CharField(), "session": catalog.SessionSerializer()},
            many=True,
        ),
    ),
    # Creator tools
    "GET /api/creator/sessions": Op(
        CREATOR, "Your sessions", page(catalog.CreatorSessionSerializer), query=[PAGE]
    ),
    "POST /api/creator/sessions": Op(
        CREATOR, "Create a session", catalog.CreatorSessionSerializer,
        catalog.SessionWriteSerializer, status=201,
    ),
    "GET /api/creator/sessions/{session_id}": Op(
        CREATOR, "One of your sessions", catalog.CreatorSessionSerializer
    ),
    "PATCH /api/creator/sessions/{session_id}": Op(
        CREATOR, "Change a session", catalog.CreatorSessionSerializer,
        catalog.SessionWriteSerializer,
        detail="Raising `capacity` offers the new seats to the waitlist first.",
    ),
    "DELETE /api/creator/sessions/{session_id}": Op(CREATOR, "Delete a session nobody booked"),
    "POST /api/creator/sessions/{session_id}/cover": Op(
        CREATOR, "Upload a cover image", catalog.CreatorSessionSerializer, IMAGE
    ),
    "POST /api/creator/sessions/{session_id}/cancel": Op(
        CREATOR, "Cancel a session and refund everyone", catalog.CreatorSessionSerializer
    ),
    "GET /api/creator/bookings": Op(
        CREATOR, "Bookings for your sessions", page(bookings.CreatorBookingSerializer),
        query=[bookings.CreatorBookingQuerySerializer, PAGE],
    ),
    "GET /api/creator/overview": Op(
        CREATOR,
        "Totals for your dashboard",
        shape(
            "CreatorOverview",
            bookings=s.IntegerField(),
            guests=s.IntegerField(),
            revenue_paise=s.IntegerField(),
            upcoming_sessions=s.IntegerField(),
        ),
    ),
    # Bookings
    "GET /api/bookings": Op(
        BOOKINGS, "Your bookings", page(bookings.BookingSerializer),
        query=[bookings.BookingQuerySerializer, PAGE],
    ),
    "POST /api/bookings": Op(
        BOOKINGS, "Book a seat", bookings.BookingSerializer, bookings.BookingCreateSerializer,
        status=201,
        detail="Free sessions are confirmed at once. Paid ones are `pending` and hold the seat for "
        "a few minutes until payment. Answers 409 when the session is full.",
    ),
    "GET /api/bookings/{booking_id}": Op(BOOKINGS, "One booking", bookings.BookingSerializer),
    "POST /api/bookings/{booking_id}/cancel": Op(
        BOOKINGS, "Cancel a booking and refund any payment", bookings.BookingSerializer
    ),
    # Payments
    "POST /api/bookings/{booking_id}/checkout": Op(
        PAYMENTS,
        "Get what the Razorpay window needs",
        shape(
            "Checkout",
            key_id=s.CharField(),
            order_id=s.CharField(),
            amount=s.IntegerField(help_text="In paise"),
            currency=s.CharField(),
            description=s.CharField(),
            timeout=s.IntegerField(help_text="Seconds left to pay"),
        ),
    ),
    "POST /api/payments/verify": Op(
        PAYMENTS, "Confirm a payment", bookings.BookingSerializer,
        payments.VerifyPaymentSerializer,
        detail="Checks the signature, order, amount and capture status with Razorpay.",
    ),
    "POST /api/payments/webhook": Op(
        PAYMENTS, "Razorpay's own report of a payment", STATUS, OpenApiTypes.OBJECT,
        detail="Must carry a valid `X-Razorpay-Signature` header.",
    ),
    # Waitlist
    "GET /api/waitlist": Op(
        WAITLIST, "Your places in line", waitlist.WaitlistEntrySerializer(many=True)
    ),
    "POST /api/waitlist": Op(
        WAITLIST, "Join the line for a full session", waitlist.WaitlistEntrySerializer,
        bookings.BookingCreateSerializer, status=201,
    ),
    "DELETE /api/waitlist/{session_id}": Op(WAITLIST, "Leave the line, or pass on an offer"),
    # After a session
    "GET /api/journey": Op(
        JOURNEY, "Your sessions and time for a period", journey.JourneySerializer,
        query=[journey.PeriodSerializer],
    ),
    "PUT /api/bookings/{booking_id}/review": Op(
        JOURNEY, "Rate and review a session you attended", bookings.BookingSerializer,
        journey.ReviewWriteSerializer,
    ),
    "DELETE /api/bookings/{booking_id}/review": Op(
        JOURNEY, "Remove your review", bookings.BookingSerializer
    ),
    "PUT /api/bookings/{booking_id}/reflection": Op(
        JOURNEY, "Save a private reflection", bookings.BookingSerializer,
        journey.ReflectionWriteSerializer, detail="Only its writer can ever read it.",
    ),
    "GET /api/creators/{creator_id}/reviews": Op(
        JOURNEY,
        "Public reviews of a teacher",
        page(
            journey.PublicReviewSerializer,
            summary=shape(
                "ReviewSummary",
                average=s.FloatField(allow_null=True),
                count=s.IntegerField(),
            ),
        ),
        query=[PAGE],
    ),
    "GET /api/favourites": Op(
        JOURNEY, "Your favourite teachers", journey.FavouriteSerializer(many=True)
    ),
    "PUT /api/favourites/{creator_id}": Op(JOURNEY, "Save a teacher"),
    "DELETE /api/favourites/{creator_id}": Op(JOURNEY, "Remove a saved teacher"),
    # Notifications
    "GET /api/notifications": Op(
        NEWS,
        "Your latest notifications",
        shape(
            "NotificationFeed",
            unread=s.IntegerField(),
            results=notifications.NotificationSerializer(many=True),
        ),
    ),
    "POST /api/notifications/read": Op(
        NEWS, "Mark notifications as read", request=notifications.MarkReadSerializer
    ),
}


class DocumentedSchema(AutoSchema):
    @property
    def op(self):
        return OPERATIONS[f"{self.method} {self.path}"]

    def get_operation_id(self):
        words = self.path.removeprefix("/api/").replace("{", "by_").replace("}", "")
        return f"{self.method.lower()}_{words.replace('/', '_').replace('-', '_')}"

    def get_tags(self):
        return [self.op.tag]

    def get_summary(self):
        return self.op.summary

    def get_description(self):
        return self.op.detail

    def get_override_parameters(self):
        return self.op.query

    def get_request_serializer(self):
        return self.op.request

    def get_response_serializers(self):
        answer = {204: None} if self.op.response is None else {self.op.status: self.op.response}
        return {**answer, "4XX": ERROR}

    def map_parsers(self):
        return ["multipart/form-data" if self.op.request is IMAGE else "application/json"]
