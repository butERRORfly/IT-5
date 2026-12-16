"""Add analytical views, business functions and integrity guards."""

from alembic import op

revision = "47e8f91a203b"
down_revision = "1f3a5709c2bd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION public.rental_cost(rate numeric, starts timestamptz, ends timestamptz)
        RETURNS numeric LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
            SELECT round(rate * greatest(1, ceil(extract(epoch FROM (ends - starts)) / 86400)), 2)
        $$
    """)
    op.execute("""
        CREATE FUNCTION public.car_has_booking(
            car uuid, starts timestamptz, ends timestamptz, excluded uuid
        ) RETURNS boolean LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp AS $$
            SELECT EXISTS (
                SELECT 1 FROM public.rentals AS r
                WHERE r.car_id = car AND r.status IN ('reserved', 'confirmed', 'active')
                  AND r.start_date < ends AND r.end_date > starts
                  AND (excluded IS NULL OR r.id <> excluded)
            )
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.rental_cost(numeric, timestamptz, timestamptz) FROM PUBLIC")
    op.execute("REVOKE ALL ON FUNCTION public.car_has_booking(uuid, timestamptz, timestamptz, uuid) FROM PUBLIC")
    op.execute("""
        CREATE VIEW public.v_rental_summary AS
        SELECT r.id AS rental_id, r.client_id, r.car_id, r.contract_number, r.status,
               r.start_date, r.end_date, r.total_cost, r.actual_pickup_at, r.actual_return_at,
               c.brand, c.model, r.pickup_location_id, pickup.name AS pickup_location,
               r.return_location_id, dropoff.name AS return_location,
               p.amount AS paid_amount, p.confirmed_at AS paid_at
        FROM public.rentals r
        JOIN public.clients client ON client.id = r.client_id
        JOIN public.cars c ON c.id = r.car_id
        JOIN public.locations pickup ON pickup.id = r.pickup_location_id
        JOIN public.locations dropoff ON dropoff.id = r.return_location_id
        LEFT JOIN public.payments p ON p.rental_id = r.id AND p.status = 'confirmed'
    """)
    op.execute("""
        CREATE VIEW public.v_car_summary AS
        SELECT c.id AS car_id, c.brand, c.model, c.status, c.daily_rate,
               c.current_location_id, l.name AS location,
               EXISTS (
                   SELECT 1 FROM public.rentals r WHERE r.car_id = c.id
                   AND r.status IN ('reserved', 'confirmed', 'active')
               ) AS has_obligations
        FROM public.cars c
        LEFT JOIN public.locations l ON l.id = c.current_location_id
    """)
    op.execute("""
        CREATE MATERIALIZED VIEW public.mv_monthly_revenue AS
        SELECT date_trunc('month', confirmed_at AT TIME ZONE 'UTC')::date AS month,
               count(*) AS payment_count, sum(amount) AS revenue
        FROM public.payments
        WHERE status = 'confirmed'
        GROUP BY 1
    """)
    op.execute("""
        CREATE FUNCTION public.refresh_monthly_revenue() RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
            REFRESH MATERIALIZED VIEW public.mv_monthly_revenue
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.refresh_monthly_revenue() FROM PUBLIC")
    op.execute("""
        CREATE FUNCTION public.check_confirmed_payment_amount() RETURNS trigger
        LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
        DECLARE expected numeric;
        BEGIN
            SELECT total_cost INTO expected FROM public.rentals WHERE id = NEW.rental_id FOR SHARE;
            IF NEW.amount IS DISTINCT FROM expected THEN
                RAISE EXCEPTION 'Confirmed payment amount differs from rental total'
                    USING ERRCODE = '23514', CONSTRAINT = 'ck_payment_matches_rental';
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER check_confirmed_payment_amount
        BEFORE INSERT OR UPDATE OF status, amount, rental_id ON public.payments
        FOR EACH ROW WHEN (NEW.status = 'confirmed')
        EXECUTE FUNCTION public.check_confirmed_payment_amount()
    """)
    op.execute("""
        CREATE FUNCTION public.check_rental_status_transition() RETURNS trigger
        LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            IF NOT (
                (OLD.status = 'draft' AND NEW.status IN ('reserved', 'cancelled'))
                OR (OLD.status = 'reserved' AND NEW.status IN ('confirmed', 'cancelled'))
                OR (OLD.status = 'confirmed' AND NEW.status = 'active')
                OR (OLD.status = 'active' AND NEW.status = 'completed')
            ) THEN
                RAISE EXCEPTION 'Invalid rental status transition'
                    USING ERRCODE = '23514', CONSTRAINT = 'ck_rental_status_transition';
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER check_rental_status_transition BEFORE UPDATE OF status ON public.rentals
        FOR EACH ROW WHEN (OLD.status IS DISTINCT FROM NEW.status)
        EXECUTE FUNCTION public.check_rental_status_transition()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER check_rental_status_transition ON public.rentals")
    op.execute("DROP FUNCTION public.check_rental_status_transition()")
    op.execute("DROP TRIGGER check_confirmed_payment_amount ON public.payments")
    op.execute("DROP FUNCTION public.check_confirmed_payment_amount()")
    op.execute("DROP FUNCTION public.refresh_monthly_revenue()")
    op.execute("DROP MATERIALIZED VIEW public.mv_monthly_revenue")
    op.execute("DROP VIEW public.v_car_summary")
    op.execute("DROP VIEW public.v_rental_summary")
    op.execute("DROP FUNCTION public.car_has_booking(uuid, timestamptz, timestamptz, uuid)")
    op.execute("DROP FUNCTION public.rental_cost(numeric, timestamptz, timestamptz)")
