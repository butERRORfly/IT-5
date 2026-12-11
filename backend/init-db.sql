\set ON_ERROR_STOP on
\getenv app_user DB_APP_USER
\getenv app_password DB_APP_PASSWORD
\getenv db_name POSTGRES_DB

BEGIN;

CREATE ROLE :"app_user" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    PASSWORD :'app_password';

GRANT CONNECT ON DATABASE :"db_name" TO :"app_user";
GRANT USAGE ON SCHEMA public TO :"app_user";

COMMIT;
