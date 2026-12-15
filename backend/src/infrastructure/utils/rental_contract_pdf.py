from datetime import UTC, datetime
from xml.sax.saxutils import escape

from reportlab.lib.styles import StyleSheet1
from reportlab.platypus import Flowable, Paragraph, Spacer

from backend.src.application.ports.rental_contract_renderer import RentalContractRendererABC
from backend.src.domain.rental import Rental, RentalContractDetails
from backend.src.infrastructure.utils.pdf import render_pdf


class ReportLabRentalContractRenderer(RentalContractRendererABC):
    def render(self, rental: Rental, details: RentalContractDetails) -> bytes:
        return render_pdf(rental_contract_template, 1, (rental, details))


def rental_contract_template(
    version: int,
    context: tuple[Rental, RentalContractDetails],
    styles: StyleSheet1,
) -> list[Flowable]:
    if version != 1:
        raise ValueError("Unsupported rental contract template version")

    rental, details = context
    normal = styles["Normal"]
    normal.fontSize = 10
    normal.leading = 14
    normal.spaceAfter = 4

    content: list[Flowable] = [
        Paragraph("Договор аренды автомобиля", styles["Title"]),
        Paragraph(escape(f"№ {rental.contract_number} от {_format_datetime(rental.created_at)}"), normal),
        Paragraph("Арендодатель: учебный сервис аренды автомобилей", normal),
    ]

    sections = (
        ("Арендатор", (
            f"ФИО: {details.full_name}",
            f"Паспорт: {details.passport_number}",
            f"Водительское удостоверение: {details.driver_license}",
            f"Телефон: {details.phone}",
        )),
        ("Автомобиль", (
            f"Марка и модель: {details.brand} {details.model}",
            f"VIN: {details.vin}",
            f"Государственный регистрационный номер: {details.license_plate}",
        )),
        ("Период и пункты аренды", (
            f"Начало: {_format_datetime(rental.start_date)}",
            f"Окончание: {_format_datetime(rental.end_date)}",
            f"Выдача: {details.pickup_name}, {details.pickup_address}",
            f"Возврат: {details.return_name}, {details.return_address}",
        )),
        ("Стоимость", (
            f"Суточный тариф: {rental.daily_rate_at_booking:.2f} руб.",
            f"Количество оплачиваемых суток: {rental.billable_days}",
            f"Итоговая стоимость: {rental.total_cost:.2f} руб.",
            "Каждый начатый 24-часовой период считается полными сутками, минимум — одни сутки.",
        )),
        ("Условия аренды", (
            "Арендодатель передаёт исправный автомобиль с документами в согласованном пункте выдачи.",
            "Арендатор оплачивает аренду, соблюдает правила дорожного движения и бережно пользуется "
            "автомобилем. При происшествии арендатор уведомляет арендодателя.",
            "Арендатор возвращает автомобиль и документы в согласованный срок и пункт возврата.",
        )),
    )
    for heading, lines in sections:
        content.append(Paragraph(heading, styles["Heading2"]))
        content.extend(Paragraph(escape(line), normal) for line in lines)

    content.extend((
        Spacer(1, 16),
        Paragraph("Подпись арендодателя ____________________", normal),
        Paragraph("Подпись арендатора ______________________", normal),
    ))
    return content


def _format_datetime(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%d.%m.%Y %H:%M:%S UTC")
