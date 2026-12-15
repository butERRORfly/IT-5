"""audit admin grants

Revision ID: 71aa5c46e2b9
Revises: 4f9043e5a159
"""

from alembic import op

revision = "71aa5c46e2b9"
down_revision = "4f9043e5a159"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION public.audit_admin_grant() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        DECLARE
            actor_id uuid;
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM public.roles WHERE id = NEW.role_id AND code = 'admin') THEN
                RETURN NEW;
            END IF;

            actor_id := NULLIF(current_setting('app.actor_user_id', true), '')::uuid;
            IF actor_id IS NULL THEN
                RAISE EXCEPTION 'Для назначения роли admin укажите инициатора';
            END IF;

            INSERT INTO public.audit_log
                (table_name, record_id, operation, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.user_id, TG_OP,
                jsonb_build_object('user_id', NEW.user_id, 'role_id', NEW.role_id),
                actor_id
            );
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.audit_admin_grant() FROM PUBLIC")
    op.execute(
        """
        CREATE TRIGGER audit_admin_grant
        AFTER INSERT ON public.user_roles
        FOR EACH ROW
        EXECUTE FUNCTION public.audit_admin_grant()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_admin_grant ON public.user_roles")
    op.execute("DROP FUNCTION public.audit_admin_grant()")
