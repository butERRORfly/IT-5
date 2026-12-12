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
GRANT SELECT, INSERT ON TABLE public.users TO :"app_user";
GRANT SELECT ON TABLE public.roles, public.user_roles TO :"app_user";
GRANT INSERT ON TABLE public.user_sessions TO :"app_user";
GRANT SELECT (user_id, session_token_hash, expires_at, revoked_at)
    ON TABLE public.user_sessions TO :"app_user";

COMMIT;
