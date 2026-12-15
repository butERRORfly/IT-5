from pathlib import Path
from secrets import token_urlsafe
from pydantic import Field, PositiveFloat, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", env_file="")

    title: str = "Сервис аренды автомобилей"

    templates_directory: Path = Field(
        default=Path(__file__).resolve().parents[2] / "templates",
        alias="TEMPLATES_DIRECTORY",
    )

    db_host: str
    db_port: int = 5432
    db_name: str
    db_user: str
    db_password: SecretStr

    s3_endpoint_url: str | None = None
    s3_bucket: str = "registration-documents"
    s3_access_key_id: str | None = None
    s3_secret_access_key: SecretStr | None = None

    payment_provider_url: str = "http://payment-simulator:8000"
    payment_provider_timeout_seconds: PositiveFloat = 3

    session_ttl_seconds: PositiveInt = 3600
    csrf_secret: SecretStr = Field(default_factory=lambda: token_urlsafe(32), min_length=32, )


settings = Settings()
