"""Create rental inspections and audit vehicle pickup.

Revision ID: 5d6c1b8fb29f
Revises: 322ec0a4618e
"""

import sqlalchemy as sa
from alembic import op

revision = "5d6c1b8fb29f"
down_revision = "322ec0a4618e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "inspections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("rental_id", sa.Uuid(), sa.ForeignKey("rentals.id"), nullable=False),
        sa.Column("inspection_type", sa.String(24), nullable=False),
        sa.Column("inspected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("mileage", sa.Integer(), nullable=False),
        sa.Column("condition_description", sa.Text(), nullable=False),
        sa.Column("result", sa.String(24), nullable=False),
        sa.Column("act_file_url", sa.Text(), nullable=True),
        sa.CheckConstraint("inspection_type IN ('pickup', 'return')", name="ck_inspections_type"),
        sa.CheckConstraint("mileage >= 0", name="ck_inspections_mileage"),
        sa.CheckConstraint("result IN ('passed', 'needs_repair', 'unfit')", name="ck_inspections_result"),
    )
    op.create_index("ix_inspections_rental_type", "inspections", ["rental_id", "inspection_type"])
    op.create_table(
        "inspection_photos",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("inspection_id", sa.Uuid(), sa.ForeignKey("inspections.id"), nullable=False),
        sa.Column("file_url", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_inspection_photos_inspection_id", "inspection_photos", ["inspection_id"])
    op.execute("""
        CREATE FUNCTION public.audit_rental_pickup() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(),
                jsonb_build_object('status', OLD.status, 'actual_pickup_at', OLD.actual_pickup_at),
                jsonb_build_object('event', 'pickup', 'status', NEW.status, 'actual_pickup_at', NEW.actual_pickup_at),
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.audit_rental_pickup() FROM PUBLIC")
    op.execute("""
        CREATE TRIGGER audit_rental_pickup
        AFTER UPDATE OF actual_pickup_at ON public.rentals
        FOR EACH ROW
        WHEN (OLD.actual_pickup_at IS NULL AND NEW.actual_pickup_at IS NOT NULL)
        EXECUTE FUNCTION public.audit_rental_pickup()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_rental_pickup ON public.rentals")
    op.execute("DROP FUNCTION public.audit_rental_pickup()")
    op.drop_index("ix_inspection_photos_inspection_id", table_name="inspection_photos")
    op.drop_table("inspection_photos")
    op.drop_index("ix_inspections_rental_type", table_name="inspections")
    op.drop_table("inspections")
