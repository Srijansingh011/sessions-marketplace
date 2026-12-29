from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.serializers import BookingSerializer

from .serializers import VerifyPaymentSerializer
from .services import PaymentService


class CheckoutController(APIView):
    throttle_scope = "payment"

    def post(self, request, booking_id):
        return Response(PaymentService().checkout(request.user, booking_id))


class VerifyPaymentController(APIView):
    throttle_scope = "payment"

    def post(self, request):
        data = VerifyPaymentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        booking = PaymentService().verify(
            request.user,
            order_id=data.validated_data["razorpay_order_id"],
            payment_id=data.validated_data["razorpay_payment_id"],
            signature=data.validated_data["razorpay_signature"],
        )
        return Response(BookingSerializer(booking).data)


class WebhookController(APIView):
    """Called by Razorpay. The HMAC signature is the authentication."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        signature = request.headers.get("X-Razorpay-Signature", "")
        PaymentService().handle_webhook(request.body, signature)
        return Response({"status": "ok"})
