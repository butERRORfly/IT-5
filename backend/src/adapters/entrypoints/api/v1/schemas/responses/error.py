from pydantic import BaseModel

from backend.src.infrastructure.constants.constants import (
    ACCESS_FORBIDDEN_DESCRIPTION,
    AUTHENTICATION_REQUIRED_DESCRIPTION,
    FLEET_AUTH_ERROR_DESCRIPTIONS,
    FLEET_CONFLICT_DESCRIPTION,
    FLEET_NOT_FOUND_DESCRIPTION,
    PAYMENT_CONFLICT_DESCRIPTION,
    PAYMENT_ERROR_DESCRIPTIONS,
    PAYMENT_RECONCILE_NOT_FOUND_DESCRIPTION,
    RENTAL_NOT_FOUND_DESCRIPTION,
    VALIDATION_ERROR_DESCRIPTION,
)


class ApiErrorSchema(BaseModel):
    code: str
    message: str
    request_id: str
    field: str | None = None


def _describe_error(description: str) -> dict[str, object]:
    return {"model": ApiErrorSchema, "description": description}


VALIDATION_ERROR_RESPONSE = _describe_error(VALIDATION_ERROR_DESCRIPTION)
INVALID_CREDENTIALS_RESPONSE = _describe_error("Неверные учётные данные")
ORIGIN_NOT_ALLOWED_RESPONSE = _describe_error("Источник запроса не разрешён")
LOGIN_CONFLICT_RESPONSE = _describe_error("Логин уже занят")
AUTHENTICATION_REQUIRED_RESPONSE = _describe_error(AUTHENTICATION_REQUIRED_DESCRIPTION)
ACCESS_FORBIDDEN_RESPONSE = _describe_error(ACCESS_FORBIDDEN_DESCRIPTION)
RENTAL_REQUEST_NOT_FOUND_RESPONSE = _describe_error("Заявка на аренду не найдена")
RENTAL_REQUEST_RESOURCE_NOT_FOUND_RESPONSE = _describe_error("Автомобиль или локация не найдены")
RENTAL_REQUEST_CONFLICT_RESPONSE = _describe_error("Заявку нельзя отменить")
REGISTRATION_REQUEST_CONFLICT_RESPONSE = _describe_error("Повторная заявка, одобренный профиль или дубликат документа")
DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE = _describe_error("Хранилище документов недоступно")
RENTAL_NOT_FOUND_RESPONSE = _describe_error(RENTAL_NOT_FOUND_DESCRIPTION)
RENTAL_DRAFT_CONFLICT_RESPONSE = _describe_error("Статус заявки или стоимость не позволяют создать договор")
RENTAL_SIGN_NOT_FOUND_RESPONSE = _describe_error("Договор или загрузка не найдены")
RENTAL_SIGN_CONFLICT_RESPONSE = _describe_error("Договор уже подписан, недоступен или возник конфликт резерва")
RENTAL_CANCEL_CONFLICT_RESPONSE = _describe_error("Договор нельзя отменить в текущем состоянии")
FLEET_AUTH_ERROR_RESPONSES = {
    status_code: _describe_error(description)
    for status_code, description in FLEET_AUTH_ERROR_DESCRIPTIONS.items()
}
FLEET_NOT_FOUND_RESPONSE = _describe_error(FLEET_NOT_FOUND_DESCRIPTION)
FLEET_CONFLICT_RESPONSE = _describe_error(FLEET_CONFLICT_DESCRIPTION)
PAYMENT_ERROR_RESPONSES = {
    status_code: _describe_error(description)
    for status_code, description in PAYMENT_ERROR_DESCRIPTIONS.items()
}
PAYMENT_CONFLICT_RESPONSE = _describe_error(PAYMENT_CONFLICT_DESCRIPTION)
PAYMENT_RECONCILE_NOT_FOUND_RESPONSE = _describe_error(PAYMENT_RECONCILE_NOT_FOUND_DESCRIPTION)
DATABASE_NOT_READY_RESPONSE = _describe_error("База данных недоступна или миграции не актуальны")
UPLOAD_NOT_FOUND_RESPONSE = _describe_error("Загрузка не найдена или срок её действия истёк")
REGISTRATION_REQUEST_NOT_FOUND_RESPONSE = _describe_error("Анкета не найдена")
REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE = _describe_error("Документ не найден")
REGISTRATION_DECISION_CONFLICT_RESPONSE = _describe_error("Решение уже принято или найден дубликат профиля")
RENTAL_CONTRACT_UNAVAILABLE_RESPONSE = _describe_error("Договор недоступен для скачивания")
RENTAL_PICKUP_NOT_FOUND_RESPONSE = _describe_error("Договор, автомобиль или загрузка не найдены")
RENTAL_PICKUP_CONFLICT_RESPONSE = _describe_error("Выдача уже зафиксирована или её условия не выполнены")
RENTAL_RETURN_NOT_FOUND_RESPONSE = _describe_error("Договор, автомобиль, локация или загрузка не найдены")
RENTAL_RETURN_CONFLICT_RESPONSE = _describe_error("Возврат уже зафиксирован или его условия не выполнены")
RENTAL_CLOSE_NOT_FOUND_RESPONSE = _describe_error("Договор, автомобиль или сохранённая квитанция не найдены")
RENTAL_CLOSE_CONFLICT_RESPONSE = _describe_error("Для закрытия нужны зафиксированный возврат, полная оплата и сверка")
RENTAL_RECEIPT_NOT_FOUND_RESPONSE = _describe_error("Договор или квитанция не найдены")
INSPECTION_DOCUMENT_NOT_FOUND_RESPONSE = _describe_error("Договор или вложение осмотра не найдены")
