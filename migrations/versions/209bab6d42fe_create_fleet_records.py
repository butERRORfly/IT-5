"""Create vehicle documents, inspections and disposals with audit.

Revision ID: 209bab6d42fe
Revises: 1f3a5709c2bd
"""

import sqlalchemy as sa
from alembic import op

revision = "209bab6d42fe"
down_revision = "1f3a5709c2bd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "car_documents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("car_id", sa.Uuid(), sa.ForeignKey("cars.id"), nullable=False),
        sa.Column("document_type", sa.String(40), nullable=False),
        sa.Column("document_number", sa.String(60)),
        sa.Column("file_url", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("document_type IN ('sts', 'pts', 'insurance')", name="ck_car_documents_type"),
    )
    op.create_index("ix_car_documents_car_id", "car_documents", ["car_id"])
    op.create_table(
        "car_inspections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("car_id", sa.Uuid(), sa.ForeignKey("cars.id"), nullable=False),
        sa.Column("inspected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("mileage", sa.Integer(), nullable=False),
        sa.Column("condition_description", sa.Text(), nullable=False),
        sa.Column("result", sa.String(24), nullable=False),
        sa.Column("act_file_url", sa.Text()),
        sa.CheckConstraint("mileage >= 0", name="ck_car_inspections_mileage"),
        sa.CheckConstraint("result IN ('passed', 'needs_repair', 'unfit')", name="ck_car_inspections_result"),
    )
    op.create_index("ix_car_inspections_car_id", "car_inspections", ["car_id"])
    op.create_table(
        "car_disposals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("car_id", sa.Uuid(), sa.ForeignKey("cars.id"), nullable=False, unique=True),
        sa.Column("disposal_type", sa.String(24), nullable=False),
        sa.Column("decision_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("document_url", sa.Text(), nullable=False),
        sa.CheckConstraint("disposal_type IN ('write_off', 'sale')", name="ck_car_disposals_type"),
    )
    op.create_index("ix_cars_status_id", "cars", ["status", "id"])
    op.execute(
        """
        CREATE FUNCTION public.audit_fleet_change() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
        DECLARE
            before_data jsonb;
            after_data jsonb;
        BEGIN
            IF TG_TABLE_NAME = 'cars' THEN
                after_data := jsonb_build_object(
                    'status', NEW.status, 'current_location_id', NEW.current_location_id,
                    'brand', NEW.brand, 'model', NEW.model,
                    'license_plate', NEW.license_plate, 'daily_rate', NEW.daily_rate
                );
                IF TG_OP = 'UPDATE' THEN
                    before_data := jsonb_build_object(
                        'status', OLD.status, 'current_location_id', OLD.current_location_id,
                        'brand', OLD.brand, 'model', OLD.model,
                        'license_plate', OLD.license_plate, 'daily_rate', OLD.daily_rate
                    );
                    IF before_data = after_data THEN
                        RETURN NEW;
                    END IF;
                END IF;
            ELSIF TG_TABLE_NAME = 'car_inspections' THEN
                after_data := jsonb_build_object(
                    'car_id', NEW.car_id, 'inspected_at', NEW.inspected_at,
                    'mileage', NEW.mileage, 'result', NEW.result
                );
            ELSE
                after_data := jsonb_build_object(
                    'car_id', NEW.car_id, 'decision_date', NEW.decision_date, 'disposal_type', NEW.disposal_type
                );
            END IF;
            INSERT INTO public.audit_log
                (table_name, record_id, operation, changed_at, old_data, new_data, actor_user_id)
            VALUES (
                TG_TABLE_NAME, NEW.id, TG_OP, clock_timestamp(), before_data, after_data,
                NULLIF(current_setting('app.actor_user_id', true), '')::uuid
            );
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION public.audit_fleet_change() FROM PUBLIC")
    op.execute(
        """
        CREATE TRIGGER audit_car_change AFTER INSERT OR UPDATE ON public.cars
        FOR EACH ROW EXECUTE FUNCTION public.audit_fleet_change()
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_car_inspection AFTER INSERT ON public.car_inspections
        FOR EACH ROW EXECUTE FUNCTION public.audit_fleet_change()
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_car_disposal AFTER INSERT ON public.car_disposals
        FOR EACH ROW EXECUTE FUNCTION public.audit_fleet_change()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_car_disposal ON public.car_disposals")
    op.execute("DROP TRIGGER audit_car_inspection ON public.car_inspections")
    op.execute("DROP TRIGGER audit_car_change ON public.cars")
    op.execute("DROP FUNCTION public.audit_fleet_change()")
    op.drop_index("ix_cars_status_id", table_name="cars")
    op.drop_table("car_disposals")
    op.drop_table("car_inspections")
    op.drop_table("car_documents")
