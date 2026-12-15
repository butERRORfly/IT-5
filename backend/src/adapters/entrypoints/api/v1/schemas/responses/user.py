from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class UserCreateResponseSchema(BaseModel):
    id: UUID
    login: str
    status: str


class UserLoginResponseSchema(BaseModel):
    user_id: UUID
    roles: list[str]
    can_rent: bool
    expires_at: datetime
    csrf_token: str


class CurrentUserResponseSchema(UserLoginResponseSchema):
    login: str
