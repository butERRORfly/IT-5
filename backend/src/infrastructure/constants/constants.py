from backend.src.application.exceptions.user import UserAlreadyExists


UNIQUE_VIOLATIONS: dict[tuple[str, str], tuple[type[Exception], str]] = {
    ("users", "users_login_key"): (UserAlreadyExists, "Этот логин уже занят"),
}
