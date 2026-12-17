"""Audit vehicle return before the rental is closed.

Revision ID: c4ad17a5e80b
Revises: 5d6c1b8fb29f
"""

from alembic import op

revision = "c4ad17a5e80b"
down_revision = "5d6c1b8fb29f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION public.audit_rental_return() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(),
                jsonb_build_object(
                    'status', OLD.status,
                    'actual_return_at', OLD.actual_return_at,
                    'actual_return_location_id', OLD.actual_return_location_id
                ),
                jsonb_build_object(
                    'event', 'return',
                    'status', NEW.status,
                    'actual_return_at', NEW.actual_return_at,
                    'actual_return_location_id', NEW.actual_return_location_id,
                    'late_return', NEW.actual_return_at > NEW.end_date,
                    'different_location', NEW.actual_return_location_id IS DISTINCT FROM NEW.return_location_id
                ),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.audit_rental_return() FROM PUBLIC")
    op.execute("""
        CREATE TRIGGER audit_rental_return
        AFTER UPDATE OF actual_return_at ON public.rentals
        FOR EACH ROW
        WHEN (OLD.actual_return_at IS NULL AND NEW.actual_return_at IS NOT NULL)
        EXECUTE FUNCTION public.audit_rental_return()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_rental_return ON public.rentals")
    op.execute("DROP FUNCTION public.audit_rental_return()")
