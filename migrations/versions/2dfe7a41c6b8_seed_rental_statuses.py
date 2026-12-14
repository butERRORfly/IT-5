"""Seed rental statuses.

Revision ID: 2dfe7a41c6b8
Revises: 6fe9d30cdb74
"""

import sqlalchemy as sa
from alembic import op

revision = "2dfe7a41c6b8"
down_revision = "6fe9d30cdb74"
branch_labels = None
depends_on = None

_STATUSES = (
    ("draft", "Проект договора", "Договор подготовлен и ожидает подписания."),
    ("reserved", "Период зарезервирован", "Договор подписан, ожидается оплата."),
    ("confirmed", "Бронь подтверждена", "Оплата принята, бронь подтверждена."),
    ("active", "Аренда начата", "Автомобиль выдан клиенту."),
    ("completed", "Аренда завершена", "Договор закрыт после возврата автомобиля."),
    ("cancelled", "Отменён", "Оформление договора или бронь отменены."),
)

rental_statuses = sa.table(
    "rental_statuses",
    sa.column("code", sa.String(24)),
    sa.column("name", sa.String(100)),
    sa.column("description", sa.Text()),
)


def upgrade() -> None:
    op.bulk_insert(
        rental_statuses,
        [
            {"code": code, "name": name, "description": description}
            for code, name, description in _STATUSES
        ],
    )


def downgrade() -> None:
    op.execute(
        rental_statuses.delete().where(
            rental_statuses.c.code.in_([code for code, _, _ in _STATUSES])
        )
    )
