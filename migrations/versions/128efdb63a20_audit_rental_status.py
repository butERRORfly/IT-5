"""Audit rental reservations and cancellations.

Revision ID: 128efdb63a20
Revises: 83d710ca4f26
"""

from alembic import op

revision = "128efdb63a20"
down_revision = "83d710ca4f26"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION public.audit_rental_status() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(),
                jsonb_build_object('status', OLD.status),
                jsonb_strip_nulls(jsonb_build_object(
                    'status', NEW.status,
                    'reason', CASE WHEN NEW.status = 'cancelled'
                        THEN NULLIF(current_setting('app.rental_cancellation_reason', true), '')
                    END
                )),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.audit_rental_status() FROM PUBLIC")
    op.execute(
        """
        CREATE TRIGGER audit_rental_status
        AFTER UPDATE OF status ON public.rentals
        FOR EACH ROW
        WHEN (
            (OLD.status = 'draft' AND NEW.status IN ('reserved', 'cancelled'))
            OR (OLD.status = 'reserved' AND NEW.status = 'cancelled')
        )
        EXECUTE FUNCTION public.audit_rental_status()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_rental_status ON public.rentals")
    op.execute("DROP FUNCTION public.audit_rental_status()")
