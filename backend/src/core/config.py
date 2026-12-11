from pathlib import Path
from pydantic import Field, SecretStr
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


settings = Settings()
