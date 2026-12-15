"""create registration documents

Revision ID: ae9513a8b7df
Revises: 9c8f1cb44605
"""

import sqlalchemy as sa
from alembic import op

revision = "ae9513a8b7df"
down_revision = "9c8f1cb44605"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "registration_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("registration_request_id", sa.Uuid(), nullable=False),
        sa.Column("document_type", sa.String(length=40), nullable=False),
        sa.Column("file_url", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["registration_request_id"], ["registration_requests.id"]),
        sa.CheckConstraint(
            "document_type IN ('passport', 'driver_license')", name="ck_registration_documents_type"
        ),
        sa.UniqueConstraint(
            "registration_request_id", "document_type", name="uq_registration_documents_request_type"
        ),
    )
    op.create_index(
        "uq_registration_requests_pending_user",
        "registration_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("uq_registration_requests_pending_user", table_name="registration_requests")
    op.drop_table("registration_documents")
