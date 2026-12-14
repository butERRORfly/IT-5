from uuid import UUID

from backend.src.application.services.unit_of_work import UnitOfWorkABC


def find_rental_client_id(
    uow: UnitOfWorkABC, user_id: UUID, roles: tuple[str, ...]
) -> UUID | None:
    if "client" not in roles:
        return None
    return uow.clients.get_approved_id(user_id)
