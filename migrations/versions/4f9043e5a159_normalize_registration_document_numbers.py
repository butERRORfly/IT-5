"""normalize registration document numbers

Revision ID: 4f9043e5a159
Revises: 47f15f32787b
"""

import sqlalchemy as sa
from alembic import op

from backend.src.domain.registration_request import normalize_document_number
from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher

revision = "4f9043e5a159"
down_revision = "47f15f32787b"
branch_labels = None
depends_on = None

_REGISTRATION_REQUESTS = sa.table(
    "registration_requests",
    sa.column("id", sa.Uuid()),
    sa.column("passport_number", sa.Text()),
    sa.column("passport_number_fingerprint", sa.LargeBinary(32)),
    sa.column("driver_license", sa.String(30)),
)
_CLIENTS = sa.table(
    "clients",
    sa.column("id", sa.Uuid()),
    sa.column("passport_number", sa.Text()),
    sa.column("passport_number_fingerprint", sa.LargeBinary(32)),
    sa.column("driver_license", sa.String(30)),
)


def upgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("Для нормализации реквизитов запустите Alembic с подключением к БД")

    cipher = get_passport_cipher()
    connection = op.get_bind()
    op.add_column(
        "registration_requests", sa.Column("passport_number_fingerprint", sa.LargeBinary(32), nullable=True),
    )

    for table in (_REGISTRATION_REQUESTS, _CLIENTS):
        stored_numbers = connection.execute(sa.select(table.c.id, table.c.passport_number, table.c.driver_license))
        for row_id, token, license_number in stored_numbers:
            original_passport = cipher.decrypt(token)
            passport_number = normalize_document_number(original_passport)
            driver_license = normalize_document_number(license_number)
            if table is _CLIENTS and passport_number == original_passport and driver_license == license_number:
                continue
            connection.execute(
                sa.update(table).where(table.c.id == row_id).values(
                    passport_number=cipher.encrypt(passport_number) if passport_number != original_passport else token,
                    passport_number_fingerprint=cipher.fingerprint(passport_number),
                    driver_license=driver_license,
                )
            )

    op.alter_column("registration_requests", "passport_number_fingerprint", nullable=False)
    op.create_index(
        "ix_registration_requests_passport_fingerprint", "registration_requests", ["passport_number_fingerprint"],
    )
    op.create_index("ix_registration_requests_driver_license", "registration_requests", ["driver_license"])


def downgrade() -> None:
    op.drop_index("ix_registration_requests_driver_license", table_name="registration_requests")
    op.drop_index("ix_registration_requests_passport_fingerprint", table_name="registration_requests")
    op.drop_column("registration_requests", "passport_number_fingerprint")
