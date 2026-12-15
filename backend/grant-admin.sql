\set ON_ERROR_STOP on

BEGIN;

SELECT id AS actor_user_id FROM public.users WHERE login = :'actor_login'
\gset
SELECT pg_catalog.set_config('app.actor_user_id', :'actor_user_id', true) AS audit_context
\gset

INSERT INTO public.user_roles (user_id, role_id)
VALUES (
    (SELECT id FROM public.users WHERE login = :'admin_login'),
    (SELECT id FROM public.roles WHERE code = 'admin')
)
ON CONFLICT (user_id, role_id) DO NOTHING;

COMMIT;

SELECT :'admin_login' AS login, 'admin' AS role;
