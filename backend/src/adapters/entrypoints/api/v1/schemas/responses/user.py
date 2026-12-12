from uuid import UUID

from pydantic import BaseModel


class UserCreateResponseSchema(BaseModel):
    id: UUID
    login: str
    status: str
