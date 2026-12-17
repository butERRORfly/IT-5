from datetime import UTC
from xml.sax.saxutils import escape

from reportlab.lib.styles import StyleSheet1
from reportlab.platypus import Flowable, Paragraph

from backend.src.application.ports.payment_receipt_renderer import PaymentReceiptRendererABC
from backend.src.domain.payment import Payment, PaymentMethod
from backend.src.domain.rental import Rental
from backend.src.infrastructure.utils.pdf import render_pdf

_PAYMENT_METHOD_LABELS = {
    PaymentMethod.CARD: "Банковская карта",
    PaymentMethod.BANK_TRANSFER: "Банковский перевод",
}


class ReportLabPaymentReceiptRenderer(PaymentReceiptRendererABC):
    def render(self, rental: Rental, payment: Payment) -> bytes:
        return render_pdf(payment_receipt_template, 1, (rental, payment))


def payment_receipt_template(
        version: int, context: tuple[Rental, Payment], styles: StyleSheet1,
) -> list[Flowable]:
    if version != 1:
        raise ValueError("Unsupported payment receipt template version")

    rental, payment = context
    if payment.confirmed_at is None or payment.external_transaction_id is None:
        raise ValueError("Payment receipt requires confirmed payment details")

    start = rental.start_date.astimezone(UTC).strftime("%d.%m.%Y %H:%M UTC")
    end = rental.end_date.astimezone(UTC).strftime("%d.%m.%Y %H:%M UTC")
    confirmed_at = payment.confirmed_at.astimezone(UTC).strftime("%d.%m.%Y %H:%M:%S UTC")
    rows = (
        f"Договор аренды № {rental.contract_number}",
        f"Плановый период аренды: {start} — {end}",
        "Получатель: учебный сервис аренды автомобилей",
        f"Сумма оплаты: {payment.amount:.2f} руб.",
        f"Способ оплаты: {_PAYMENT_METHOD_LABELS[payment.payment_method]}",
        f"Платёж № {payment.id}",
        f"Операция платёжного сервиса: {payment.external_transaction_id}",
        f"Оплата подтверждена: {confirmed_at}",
    )
    normal = styles["Normal"]
    normal.leading = 14
    normal.spaceAfter = 4
    return [
        Paragraph("Квитанция об оплате аренды", styles["Title"]),
        *(Paragraph(escape(row), normal) for row in rows),
    ]
