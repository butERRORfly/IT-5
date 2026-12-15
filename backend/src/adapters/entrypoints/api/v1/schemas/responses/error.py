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
REGISTRATION_REQUEST_CONFLICT_RESPONSE = _describe_error("Повторная заявка, одобренный профиль или дубликат документа")
DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE = _describe_error("Хранилище документов недоступно")
RENTAL_NOT_FOUND_RESPONSE = _describe_error("Договор аренды не найден")
RENTAL_DRAFT_CONFLICT_RESPONSE = _describe_error("Статус заявки или стоимость не позволяют создать договор")
RENTAL_SIGN_NOT_FOUND_RESPONSE = _describe_error("Договор или загрузка не найдены")
RENTAL_SIGN_CONFLICT_RESPONSE = _describe_error("Договор уже подписан, недоступен или возник конфликт резерва")
RENTAL_CANCEL_CONFLICT_RESPONSE = _describe_error("Договор нельзя отменить в текущем состоянии")
DATABASE_NOT_READY_RESPONSE = _describe_error("База данных недоступна или миграции не актуальны")
UPLOAD_NOT_FOUND_RESPONSE = _describe_error("Загрузка не найдена или срок её действия истёк")
REGISTRATION_REQUEST_NOT_FOUND_RESPONSE = _describe_error("Анкета не найдена")
REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE = _describe_error("Документ не найден")
REGISTRATION_DECISION_CONFLICT_RESPONSE = _describe_error("Решение уже принято или найден дубликат профиля")
RENTAL_CONTRACT_UNAVAILABLE_RESPONSE = _describe_error("Договор недоступен для скачивания")
