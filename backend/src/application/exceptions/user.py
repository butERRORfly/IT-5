class UserAlreadyExists(Exception):
    def __init__(self, message: str = "Пользователь уже существуе"):
        super().__init__(message)
