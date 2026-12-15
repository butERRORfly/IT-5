"""audit registration decisions

Revision ID: 47f15f32787b
Revises: 6fe9d30cdb74
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "47f15f32787b"
down_revision = "6fe9d30cdb74"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("table_name", sa.Text(), nullable=False),
        sa.Column("record_id", sa.Uuid(), nullable=False),
        sa.Column("operation", sa.Text(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("old_data", JSONB()),
        sa.Column("new_data", JSONB()),
        sa.Column("actor_user_id", sa.Uuid(), sa.ForeignKey("users.id")),
    )
    op.create_index("ix_audit_log_table_record", "audit_log", ["table_name", "record_id"])
    op.create_index(
        "ix_registration_requests_status_submitted", "registration_requests", ["status", "submitted_at", "id"],
    )
    op.create_index(
        "ix_registration_requests_user_submitted", "registration_requests", ["user_id", "submitted_at", "id"],
    )
    op.execute(
        """
        CREATE FUNCTION public.audit_registration_decision() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            INSERT INTO public.audit_log
                (table_name, record_id, operation, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP,
                jsonb_build_object('status', OLD.status),
                jsonb_build_object('status', NEW.status, 'reviewed_at', NEW.reviewed_at),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.audit_registration_decision() FROM PUBLIC")
    op.execute(
        """
        CREATE TRIGGER audit_registration_decision
        AFTER UPDATE OF status ON public.registration_requests
        FOR EACH ROW
        WHEN (OLD.status = 'pending' AND NEW.status IN ('approved', 'rejected'))
        EXECUTE FUNCTION public.audit_registration_decision()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_registration_decision ON public.registration_requests")
    op.execute("DROP FUNCTION public.audit_registration_decision()")
    op.drop_index("ix_registration_requests_user_submitted", table_name="registration_requests")
    op.drop_index("ix_registration_requests_status_submitted", table_name="registration_requests")
    op.drop_table("audit_log")
