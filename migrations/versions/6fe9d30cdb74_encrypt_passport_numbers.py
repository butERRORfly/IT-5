"""encrypt passport numbers

Revision ID: 6fe9d30cdb74
Revises: ae9513a8b7df
"""

import sqlalchemy as sa
from alembic import op

from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher

revision = "6fe9d30cdb74"
down_revision = "ae9513a8b7df"
branch_labels = None
depends_on = None

_REGISTRATION_REQUESTS = sa.table(
    "registration_requests",
    sa.column("id", sa.Uuid()),
    sa.column("passport_number", sa.Text()),
)
_CLIENTS = sa.table(
    "clients",
    sa.column("id", sa.Uuid()),
    sa.column("passport_number", sa.Text()),
    sa.column("passport_number_fingerprint", sa.LargeBinary(32)),
)


def upgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("Для шифрования паспортных номеров запустите Alembic с подключением к БД")

    cipher = get_passport_cipher()
    connection = op.get_bind()
    op.add_column("clients", sa.Column("passport_number_fingerprint", sa.LargeBinary(32), nullable=True))

    for table in (_REGISTRATION_REQUESTS, _CLIENTS):
        op.alter_column(table.name, "passport_number", type_=sa.Text(), existing_type=sa.String(30))
        existing_numbers = connection.execute(sa.select(table.c.id, table.c.passport_number))
        for row_id, passport_number in existing_numbers:
            values: dict[str, str | bytes] = {"passport_number": cipher.encrypt(passport_number)}
            if table is _CLIENTS:
                values["passport_number_fingerprint"] = cipher.fingerprint(passport_number)
            connection.execute(sa.update(table).where(table.c.id == row_id).values(**values))

    op.alter_column("clients", "passport_number_fingerprint", nullable=False)
    op.create_unique_constraint("uq_clients_passport_number_fingerprint", "clients", ["passport_number_fingerprint"])
    op.drop_constraint("clients_passport_number_key", "clients", type_="unique")


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("Для расшифровки паспортных номеров запустите Alembic с подключением к БД")

    cipher = get_passport_cipher()
    connection = op.get_bind()

    for table in (_REGISTRATION_REQUESTS, _CLIENTS):
        stored_numbers = connection.execute(sa.select(table.c.id, table.c.passport_number))
        for row_id, token in stored_numbers:
            connection.execute(
                sa.update(table).where(table.c.id == row_id).values(passport_number=cipher.decrypt(token))
            )
        op.alter_column(table.name, "passport_number", type_=sa.String(30), existing_type=sa.Text())

    op.create_unique_constraint("clients_passport_number_key", "clients", ["passport_number"])
    op.drop_constraint("uq_clients_passport_number_fingerprint", "clients", type_="unique")
    op.drop_column("clients", "passport_number_fingerprint")
