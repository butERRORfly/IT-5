"""Index confirmed payments for revenue reports."""

import sqlalchemy as sa
from alembic import op

revision = "8fd33134a605"
down_revision = "47e8f91a203b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_payments_confirmed_at", "payments", ["confirmed_at"],
        postgresql_include=["rental_id", "amount"],
        postgresql_where=sa.text("status = 'confirmed'"),
    )


def downgrade() -> None:
    op.drop_index("ix_payments_confirmed_at", table_name="payments")
