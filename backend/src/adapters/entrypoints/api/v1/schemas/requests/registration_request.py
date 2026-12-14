import re
import unicodedata

import phonenumbers
from fastapi import UploadFile
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from backend.src.infrastructure.constants.constants import DOCUMENT_NUMBER, PHONE_NUMBER, SPACE_TRANSLATION


class RegistrationRequestForm(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    full_name: str = Field(min_length=1, max_length=200)
    passport_number: str = Field(min_length=1, max_length=30)
    driver_license: str = Field(min_length=1, max_length=30)
    phone: str = Field(min_length=1, max_length=30)
    passport_document: UploadFile
    driver_license_document: UploadFile

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        words = unicodedata.normalize("NFC", value).split()
        if len(words) < 2 or not all(
                part.isalpha() for word in words for part in re.split(r"[-'’]", word)
        ):
            raise PydanticCustomError(
                "registration_invalid_full_name",
                "Укажите фамилию и имя буквами. Отчество добавьте при наличии.",
            )
        return " ".join(words)

    @field_validator("passport_number", "driver_license")
    @classmethod
    def validate_document_number(cls, value: str) -> str:
        match = DOCUMENT_NUMBER.fullmatch(value.translate(SPACE_TRANSLATION))
        if match is None:
            raise PydanticCustomError(
                "registration_invalid_document_number",
                "Укажите 4 цифры серии и 6 цифр номера, например 1234 567890.",
            )
        return f"{match[1]}{match[2]} {match[3]}"

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        value = value.translate(SPACE_TRANSLATION)
        if PHONE_NUMBER.fullmatch(value) is not None:
            try:
                phone = phonenumbers.parse(value, "RU")
            except phonenumbers.NumberParseException:
                pass
            else:
                if phonenumbers.is_valid_number(phone):
                    return phonenumbers.format_number(phone, phonenumbers.PhoneNumberFormat.E164)
        raise PydanticCustomError(
            "registration_invalid_phone",
            "Введите телефон с кодом страны, например +7 900 123-45-67.",
        )
