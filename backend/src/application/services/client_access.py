from uuid import UUID

from backend.src.application.exceptions.rental_request import ClientApprovalRequired, RentalNotFound
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.rental import Rental


def find_rental_client_id(
    uow: UnitOfWorkABC, user_id: UUID, roles: tuple[str, ...]
) -> UUID | None:
    if "client" not in roles:
        return None
    return uow.clients.get_approved_id(user_id)


def get_accessible_rental(
        uow: UnitOfWorkABC, rental_id: UUID, client_id: UUID | None, roles: tuple[str, ...],
) -> Rental:
    if "admin" in roles:
        client_id = None
    elif client_id is None:
        raise ClientApprovalRequired()
    rental = uow.rentals.get_by_id(rental_id, client_id=client_id)
    if rental is None:
        raise RentalNotFound()
    return rental
