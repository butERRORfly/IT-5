class UserAlreadyExists(Exception):
    def __init__(self, message: str = "Пользователь уже существует"):
        super().__init__(message)


class InvalidCredentials(Exception):
    def __init__(self, message: str = "Неверный логин или пароль") -> None:
        super().__init__(message)
