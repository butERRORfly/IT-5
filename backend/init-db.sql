\set ON_ERROR_STOP on
\getenv app_user DB_APP_USER
\getenv app_password DB_APP_PASSWORD

SELECT current_database() AS db_name
\gset

BEGIN;

SELECT format(
    'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD %L',
    :'app_user',
    :'app_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user')
\gexec

GRANT CONNECT ON DATABASE :"db_name" TO :"app_user";
GRANT USAGE ON SCHEMA public TO :"app_user";
GRANT SELECT (version_num) ON TABLE public.alembic_version TO :"app_user";
GRANT SELECT, INSERT ON TABLE public.users TO :"app_user";
GRANT SELECT ON TABLE public.roles, public.user_roles TO :"app_user";
GRANT INSERT ON TABLE public.user_sessions TO :"app_user";
GRANT SELECT (id, user_id, session_token_hash, expires_at, revoked_at)
    ON TABLE public.user_sessions TO :"app_user";
GRANT UPDATE (revoked_at) ON TABLE public.user_sessions TO :"app_user";

SELECT to_regclass('public.rental_requests') IS NOT NULL AS has_rental_requests
\gset
\if :has_rental_requests
GRANT SELECT (id, user_id, registration_request_id, full_name, passport_number, driver_license, phone) ON TABLE public.clients TO :"app_user";
GRANT SELECT (id, status, current_location_id, daily_rate, brand, model, vin, license_plate, registered_at),
    INSERT, UPDATE (brand, model, license_plate, daily_rate, current_location_id, status)
    ON TABLE public.cars TO :"app_user";
REVOKE UPDATE (id) ON TABLE public.cars FROM :"app_user";
GRANT SELECT (id, name, address) ON TABLE public.locations TO :"app_user";
GRANT SELECT (
    id, request_id, client_id, car_id, pickup_location_id, return_location_id,
    contract_number, start_date, end_date, daily_rate_at_booking, total_cost, status,
    created_at, signed_at, actual_pickup_at, actual_return_at, actual_return_location_id, closed_at, contract_file_url
), INSERT, UPDATE (status, signed_at, contract_file_url) ON TABLE public.rentals TO :"app_user";
GRANT SELECT, INSERT, UPDATE (status) ON TABLE public.rental_requests TO :"app_user";
GRANT SELECT, INSERT ON TABLE public.car_documents, public.car_inspections, public.car_disposals TO :"app_user";
\endif

SELECT to_regclass('public.inspection_photos') IS NOT NULL AS has_rental_inspections
\gset
\if :has_rental_inspections
GRANT UPDATE (actual_pickup_at) ON TABLE public.rentals TO :"app_user";
GRANT SELECT, INSERT ON TABLE public.inspections, public.inspection_photos TO :"app_user";
\else
REVOKE UPDATE (actual_pickup_at) ON TABLE public.rentals FROM :"app_user";
\endif

SELECT to_regprocedure('public.audit_rental_return()') IS NOT NULL AS has_rental_return_audit
\gset
\if :has_rental_return_audit
GRANT UPDATE (actual_return_at, actual_return_location_id) ON TABLE public.rentals TO :"app_user";
\else
REVOKE UPDATE (actual_return_at, actual_return_location_id) ON TABLE public.rentals FROM :"app_user";
\endif

SELECT to_regprocedure('public.audit_rental_close()') IS NOT NULL AS has_rental_close_audit
\gset
\if :has_rental_close_audit
GRANT UPDATE (closed_at) ON TABLE public.rentals TO :"app_user";
\else
REVOKE UPDATE (closed_at) ON TABLE public.rentals FROM :"app_user";
\endif

GRANT INSERT ON TABLE public.registration_requests, public.registration_documents TO :"app_user";
GRANT SELECT ON TABLE public.registration_requests, public.registration_documents TO :"app_user";
GRANT UPDATE (status, reviewed_at, reviewed_by_user_id, rejection_reason)
    ON TABLE public.registration_requests TO :"app_user";
GRANT INSERT ON TABLE public.clients, public.user_roles TO :"app_user";

GRANT SELECT, INSERT, UPDATE (status, external_transaction_id, confirmed_at, receipt_file_url)
    ON TABLE public.payments TO :"app_user";

GRANT SELECT ON TABLE public.v_car_summary, public.v_rental_summary, public.mv_monthly_revenue TO :"app_user";
GRANT EXECUTE ON FUNCTION public.refresh_monthly_revenue() TO :"app_user";
GRANT EXECUTE ON FUNCTION public.rental_cost(numeric, timestamptz, timestamptz),
    public.car_has_booking(uuid, timestamptz, timestamptz, uuid) TO :"app_user";

COMMIT;
