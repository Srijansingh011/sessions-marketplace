from .models import Payment


class PaymentRepository:
    def create(self, **fields):
        return Payment.objects.create(**fields)

    def by_order(self, order_id):
        return Payment.objects.select_related("booking").filter(order_id=order_id).first()

    def open_for(self, booking):
        return booking.payments.filter(status=Payment.Status.CREATED).order_by("-pk").first()

    def lock(self, payment_pk):
        return Payment.objects.select_for_update().get(pk=payment_pk)

    def lock_paid(self, booking):
        return list(
            Payment.objects.select_for_update().filter(booking=booking, status=Payment.Status.PAID)
        )

    def awaiting_refund(self, booking_id=None, session_id=None):
        query = Payment.objects.filter(status=Payment.Status.REFUND_PENDING)
        if booking_id:
            query = query.filter(booking_id=booking_id)
        if session_id:
            query = query.filter(booking__session_id=session_id)
        return list(query.values_list("pk", flat=True))

    def update(self, payment, **fields):
        for name, value in fields.items():
            setattr(payment, name, value)
        payment.save(update_fields=[*fields, "updated_at"])
        return payment
