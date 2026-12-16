from sqlalchemy import text

from backend.src.domain.statistics import StatisticsReport

AVAILABLE_CARS = text("""
    SELECT c.car_id, c.brand, c.model, c.daily_rate, c.current_location_id, c.location
    FROM public.v_car_summary c
    WHERE c.status = 'available' AND c.current_location_id IS NOT NULL
      AND (CAST(:location_id AS uuid) IS NULL OR c.current_location_id = :location_id)
      AND NOT EXISTS (
          SELECT 1 FROM public.rentals r
          WHERE r.car_id = c.car_id AND r.status IN ('reserved', 'confirmed', 'active')
            AND r.start_date < :period_to AND r.end_date > :period_from
      )
    ORDER BY c.car_id LIMIT :limit OFFSET :offset
""")

RENTALS = text("""
    SELECT rental_id, client_id, car_id, contract_number, status, brand, model,
           pickup_location, return_location, start_date, end_date, total_cost, paid_amount, paid_at
    FROM public.v_rental_summary
    WHERE start_date < :period_to AND end_date > :period_from
      AND (CAST(:client_id AS uuid) IS NULL OR client_id = :client_id)
      AND (CAST(:status AS text) IS NULL OR status = :status)
    ORDER BY start_date DESC, rental_id DESC LIMIT :limit OFFSET :offset
""")

LOCATION_REVENUE = text("""
    SELECT pickup_location_id, pickup_location, count(*) AS payment_count, sum(paid_amount) AS revenue
    FROM public.v_rental_summary
    WHERE paid_at >= :period_from AND paid_at < :period_to
    GROUP BY pickup_location_id, pickup_location
    ORDER BY revenue DESC, pickup_location_id LIMIT :limit OFFSET :offset
""")

LOYAL_CLIENTS = text("""
    SELECT client_id, count(*) AS completed_rentals
    FROM public.rentals
    WHERE status = 'completed' AND closed_at >= :period_from AND closed_at < :period_to
    GROUP BY client_id HAVING count(*) >= :min_rentals
    ORDER BY completed_rentals DESC, client_id LIMIT :limit OFFSET :offset
""")

REQUEST_STATUSES = text("""
    SELECT count(*) AS total,
           count(*) FILTER (WHERE status = 'pending') AS pending,
           count(*) FILTER (WHERE status = 'approved') AS approved,
           count(*) FILTER (WHERE status = 'rejected') AS rejected,
           count(*) FILTER (WHERE status = 'cancelled') AS cancelled
    FROM public.rental_requests
    WHERE submitted_at >= :period_from AND submitted_at < :period_to
""")

UNPAID_RENTALS = text("""
    WITH unpaid AS (
        SELECT rental_id, contract_number, client_id, car_id, start_date, total_cost
        FROM public.v_rental_summary
        WHERE status = 'reserved' AND paid_at IS NULL
          AND start_date < :period_to AND end_date > :period_from
        ORDER BY start_date, rental_id LIMIT :limit OFFSET :offset
    ), ranked_attempts AS (
        SELECT p.rental_id, p.id, p.status, p.created_at,
               row_number() OVER (PARTITION BY p.rental_id ORDER BY p.created_at DESC, p.id DESC) AS position
        FROM public.payments p JOIN unpaid u ON u.rental_id = p.rental_id
    )
    SELECT u.*, p.id AS payment_id, p.status AS payment_status, p.created_at AS payment_created_at
    FROM unpaid u LEFT JOIN ranked_attempts p ON p.rental_id = u.rental_id AND p.position = 1
    ORDER BY u.start_date, u.rental_id
""")

MONTHLY_REVENUE = text("""
    WITH months AS (
        SELECT generate_series(
            date_trunc('month', CAST(:period_from AS timestamptz) AT TIME ZONE 'UTC') - interval '1 month',
            date_trunc('month', (CAST(:period_to AS timestamptz) - interval '1 microsecond') AT TIME ZONE 'UTC'),
            interval '1 month'
        )::date AS month
    ), amounts AS (
        SELECT m.month, coalesce(r.payment_count, 0) AS payment_count, coalesce(r.revenue, 0) AS revenue
        FROM months m LEFT JOIN public.mv_monthly_revenue r USING (month)
    ), changes AS (
        SELECT *, revenue - lag(revenue) OVER (ORDER BY month) AS change FROM amounts
    )
    SELECT *, sum(revenue) OVER (ORDER BY month ROWS UNBOUNDED PRECEDING) AS cumulative_revenue
    FROM changes
    WHERE month >= date_trunc('month', CAST(:period_from AS timestamptz) AT TIME ZONE 'UTC')::date
    ORDER BY month
""")

CAR_RANKING = text("""
    WITH actual_use AS (
        SELECT car_id, count(*) AS rental_count,
               range_agg(tstzrange(greatest(actual_pickup_at, :period_from),
                                   least(coalesce(actual_return_at, now()), :period_to), '[)')) AS used_periods
        FROM public.rentals
        WHERE status IN ('active', 'completed') AND actual_pickup_at < :period_to
          AND least(coalesce(actual_return_at, now()), :period_to) > greatest(actual_pickup_at, :period_from)
        GROUP BY car_id
    ), utilization AS (
        SELECT u.car_id, u.rental_count,
               sum(extract(epoch FROM upper(bounds) - lower(bounds))) AS used_seconds
        FROM actual_use u CROSS JOIN LATERAL unnest(u.used_periods) AS bounds
        GROUP BY u.car_id, u.rental_count
    ), paid AS (
        SELECT car_id, sum(paid_amount) AS revenue
        FROM public.v_rental_summary
        WHERE paid_at >= :period_from AND paid_at < :period_to
        GROUP BY car_id
    ), metrics AS (
        SELECT c.car_id, c.brand, c.model, c.status, coalesce(u.rental_count, 0) AS rental_count,
               coalesce(p.revenue, 0) AS revenue,
               round(100 * coalesce(u.used_seconds, 0) /
                     extract(epoch FROM CAST(:period_to AS timestamptz) - CAST(:period_from AS timestamptz)), 2)
                   AS utilization_percent
        FROM public.v_car_summary c
        LEFT JOIN utilization u USING (car_id)
        LEFT JOIN paid p USING (car_id)
    )
    SELECT *, rank() OVER (ORDER BY rental_count DESC) AS rental_rank,
              rank() OVER (ORDER BY revenue DESC) AS revenue_rank,
              rank() OVER (ORDER BY utilization_percent DESC) AS utilization_rank
    FROM metrics
    ORDER BY rental_rank, revenue_rank, car_id LIMIT :limit OFFSET :offset
""")

REPORT_STATEMENTS = {
    StatisticsReport.AVAILABLE_CARS: AVAILABLE_CARS,
    StatisticsReport.RENTALS: RENTALS,
    StatisticsReport.LOCATION_REVENUE: LOCATION_REVENUE,
    StatisticsReport.LOYAL_CLIENTS: LOYAL_CLIENTS,
    StatisticsReport.REQUEST_STATUSES: REQUEST_STATUSES,
    StatisticsReport.UNPAID_RENTALS: UNPAID_RENTALS,
    StatisticsReport.MONTHLY_REVENUE: MONTHLY_REVENUE,
    StatisticsReport.CAR_RANKING: CAR_RANKING,
}
REFRESH_MONTHLY_REVENUE = text("SELECT public.refresh_monthly_revenue()")
