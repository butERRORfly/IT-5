"""Create and audit payment attempts.

Revision ID: 1f3a5709c2bd
Revises: 128efdb63a20
"""

import sqlalchemy as sa
from alembic import op

revision = "1f3a5709c2bd"
down_revision = "128efdb63a20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("rental_id", sa.Uuid(), sa.ForeignKey("rentals.id"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("external_transaction_id", sa.String(120)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("receipt_file_url", sa.Text()),
        sa.CheckConstraint("amount >= 0 AND amount <= 9999999999.99", name="ck_payments_amount"),
        sa.CheckConstraint("status IN ('pending', 'confirmed', 'failed')", name="ck_payments_status"),
        sa.CheckConstraint(
            "status != 'confirmed' OR (external_transaction_id IS NOT NULL AND confirmed_at IS NOT NULL)",
            name="ck_payments_confirmed_fields",
        ),
        sa.UniqueConstraint("external_transaction_id", name="uq_payments_external_transaction_id"),
    )
    op.create_index("ix_payments_rental_history", "payments", ["rental_id", "created_at", "id"])
    op.create_index(
        "uq_payments_rental_pending", "payments", ["rental_id"],
        unique=True, postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_index(
        "uq_payments_rental_confirmed", "payments", ["rental_id"],
        unique=True, postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.execute(
        """
        CREATE FUNCTION public.audit_payment_status() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        DECLARE
            previous_data jsonb;
        BEGIN
            IF TG_OP = 'UPDATE' THEN
                IF OLD.status = NEW.status THEN
                    RETURN NEW;
                END IF;
                previous_data := jsonb_build_object('status', OLD.status);
            END IF;
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(), previous_data,
                jsonb_build_object('status', NEW.status, 'rental_id', NEW.rental_id),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.audit_payment_status() FROM PUBLIC")
    op.execute(
        """
        CREATE TRIGGER audit_payment_status
        AFTER INSERT OR UPDATE OF status ON public.payments
        FOR EACH ROW EXECUTE FUNCTION public.audit_payment_status()
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_rental_payment_confirmation
        AFTER UPDATE OF status ON public.rentals
        FOR EACH ROW WHEN (OLD.status = 'reserved' AND NEW.status = 'confirmed')
        EXECUTE FUNCTION public.audit_rental_status()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_rental_payment_confirmation ON public.rentals")
    op.execute("DROP TRIGGER audit_payment_status ON public.payments")
    op.execute("DROP FUNCTION public.audit_payment_status()")
    op.drop_table("payments")
