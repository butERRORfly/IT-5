WITH generated AS (
    SELECT n, n % 10 AS scenario,
           md5('client:' || :seed || ':' || (1 + (n - 1 + :shift) % :clients))::uuid AS client_id,
           md5('car:' || :seed || ':' || (1 + (n - 1) % :cars))::uuid AS car_id,
           md5('request:' || :seed || ':' || n)::uuid AS request_id,
           md5('rental:' || :seed || ':' || n)::uuid AS rental_id,
           timestamptz '2025-01-15 09:00:00+00'
               + ((n - 1) / :cars) * interval '4 days' AS starts
    FROM generate_series(CAST(:first AS integer), CAST(:last AS integer)) AS n
), source AS (
    SELECT g.*, c.daily_rate, coalesce(c.current_location_id, :fallback) AS location_id
    FROM generated g JOIN cars c ON c.id = g.car_id
), requests AS (
    INSERT INTO rental_requests (
        id, client_id, car_id, pickup_location_id, return_location_id,
        requested_start_at, requested_end_at, status, submitted_at, reviewed_at, rejection_reason
    )
    SELECT request_id, client_id, car_id, location_id, location_id, starts, starts + interval '48 hours',
           CASE scenario WHEN 0 THEN 'pending' WHEN 9 THEN 'rejected' ELSE 'approved' END,
           starts - interval '4 days',
           CASE WHEN scenario <> 0 THEN starts - interval '3 days' END,
           CASE WHEN scenario = 9 THEN 'Нет подходящего предложения' END
    FROM source
    RETURNING id
)
    INSERT INTO rentals (
        id, request_id, client_id, car_id, pickup_location_id, return_location_id,
        actual_return_location_id, contract_number, start_date, end_date, daily_rate_at_booking,
        total_cost, status, created_at, signed_at, actual_pickup_at, actual_return_at, closed_at
    )
    SELECT s.rental_id, s.request_id, s.client_id, s.car_id, s.location_id, s.location_id,
           CASE WHEN s.scenario IN (5, 6, 7) THEN s.location_id END,
           'LAB-' || s.n, s.starts, s.starts + interval '48 hours', s.daily_rate,
           public.rental_cost(s.daily_rate, s.starts, s.starts + interval '48 hours'),
           CASE s.scenario WHEN 1 THEN 'draft' WHEN 2 THEN 'reserved' WHEN 3 THEN 'reserved'
                WHEN 4 THEN 'confirmed' WHEN 5 THEN 'active' WHEN 8 THEN 'cancelled' ELSE 'completed' END,
           s.starts - interval '3 days', CASE WHEN s.scenario BETWEEN 2 AND 7 THEN s.starts - interval '1 day' END,
           CASE WHEN s.scenario IN (5, 6, 7) THEN s.starts END,
           CASE WHEN s.scenario IN (5, 6, 7) THEN s.starts + interval '46 hours' END,
           CASE WHEN s.scenario IN (6, 7) THEN s.starts + interval '49 hours' END
    FROM source s JOIN requests q ON q.id = s.request_id
    WHERE s.scenario BETWEEN 1 AND 8
;

-- payment batch
INSERT INTO payments (id, rental_id, amount, payment_method, status, external_transaction_id, created_at, confirmed_at)
SELECT md5('payment:' || :seed || ':' || n)::uuid, c.id, c.total_cost, 'card',
       CASE n % 10 WHEN 2 THEN 'pending' WHEN 3 THEN 'failed' ELSE 'confirmed' END,
       CASE WHEN n % 10 <> 2 THEN 'lab-' || n END, c.start_date - interval '20 hours',
       CASE WHEN n % 10 BETWEEN 4 AND 7 THEN c.start_date - interval '18 hours' END
FROM generate_series(CAST(:first AS integer), CAST(:last AS integer)) AS n
JOIN rentals c ON c.id = md5('rental:' || :seed || ':' || n)::uuid
WHERE n % 10 BETWEEN 2 AND 7
