"""Audit rental closing and the administrator's resolution note.

Revision ID: d4725e0a91bc
Revises: c4ad17a5e80b
"""

from alembic import op

revision = "d4725e0a91bc"
down_revision = "c4ad17a5e80b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION public.audit_rental_close() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(),
                jsonb_build_object('status', OLD.status, 'closed_at', OLD.closed_at),
                jsonb_strip_nulls(jsonb_build_object(
                    'event', 'close',
                    'status', NEW.status,
                    'closed_at', NEW.closed_at,
                    'resolution_note', NULLIF(current_setting('app.rental_resolution_note', true), '')
                )),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.audit_rental_close() FROM PUBLIC")
    op.execute("""
        CREATE TRIGGER audit_rental_close
        AFTER UPDATE OF status, closed_at ON public.rentals
        FOR EACH ROW
        WHEN (
            OLD.status = 'active' AND NEW.status = 'completed'
            AND OLD.closed_at IS NULL AND NEW.closed_at IS NOT NULL
        )
        EXECUTE FUNCTION public.audit_rental_close()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_rental_close ON public.rentals")
    op.execute("DROP FUNCTION public.audit_rental_close()")
