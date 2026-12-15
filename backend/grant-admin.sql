\set ON_ERROR_STOP on

INSERT INTO public.user_roles (user_id, role_id)
VALUES (
    (SELECT id FROM public.users WHERE login = :'admin_login'),
    (SELECT id FROM public.roles WHERE code = 'admin')
)
ON CONFLICT (user_id, role_id) DO NOTHING;
