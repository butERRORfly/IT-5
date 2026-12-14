from backend.src.application.exceptions.user import UserAlreadyExists

SESSION_COOKIE_NAME = "session"

RESPONSE_PATH_API = "/api/v1"

UNIQUE_VIOLATIONS: dict[tuple[str, str], tuple[type[Exception], str]] = {
    ("users", "users_login_key"): (UserAlreadyExists, "Этот логин уже занят"),
}
