from pydantic import BaseModel, Field, SecretStr


class UserCreateRequestSchema(BaseModel):
    login: str = Field(min_length=1, max_length=50)
    password: SecretStr


class UserLoginRequestSchema(BaseModel):
    login: str = Field(min_length=1, max_length=50)
    password: SecretStr
