from pydantic import BaseModel


class ApiErrorSchema(BaseModel):
    code: str
    message: str
    request_id: str
    field: str | None = None


def _describe_error(description: str) -> dict[str, object]:
    return {"model": ApiErrorSchema, "description": description}


VALIDATION_ERROR_RESPONSE = _describe_error("Ошибка валидации запроса")
INVALID_CREDENTIALS_RESPONSE = _describe_error("Неверные учётные данные")
ORIGIN_NOT_ALLOWED_RESPONSE = _describe_error("Источник запроса не разрешён")
LOGIN_CONFLICT_RESPONSE = _describe_error("Логин уже занят")
AUTHENTICATION_REQUIRED_RESPONSE = _describe_error("Требуется активная сессия")
ACCESS_FORBIDDEN_RESPONSE = _describe_error("Доступ запрещён")
RENTAL_REQUEST_NOT_FOUND_RESPONSE = _describe_error("Заявка на аренду не найдена")
RENTAL_REQUEST_RESOURCE_NOT_FOUND_RESPONSE = _describe_error("Автомобиль или локация не найдены")
RENTAL_REQUEST_CONFLICT_RESPONSE = _describe_error("Заявку нельзя отменить")
REGISTRATION_REQUEST_CONFLICT_RESPONSE = _describe_error("Уже есть заявка на рассмотрении или одобренный профиль")
DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE = _describe_error("Хранилище документов недоступно")
RENTAL_NOT_FOUND_RESPONSE = _describe_error("Договор аренды не найден")
RENTAL_DRAFT_CONFLICT_RESPONSE = _describe_error("Статус заявки или стоимость не позволяют создать договор")
