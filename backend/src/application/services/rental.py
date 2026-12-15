from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPrice,
    RentalContractUnavailable,
    RentalNotFound,
    RentalRequestNotApproved,
    RentalRequestNotFound,
)
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.file_storage import PDF_MEDIA_TYPE, upload_content_type
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.files import UploadPurpose
from backend.src.domain.rental import Rental, RentalContractDetails, RentalStatus, billable_days
from backend.src.domain.rental_request import RentalRequestStatus
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES
from backend.src.infrastructure.utils.pdf import render_pdf
from backend.src.infrastructure.utils.rental_contract_pdf import rental_contract_template

_MAX_PRICE = Decimal("9999999999.99")
_CENT = Decimal("0.01")


class RentalService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def create_draft(self, client_id: UUID, request_id: UUID) -> tuple[Rental, bool]:
        with self._uow as uow:
            request = uow.rental_requests.get_owned(request_id, client_id, for_update=True)
            if request is None:
                raise RentalRequestNotFound()
            existing = uow.rentals.get_by_request_id(request.id)
            if existing is not None:
                return existing, False
            if request.status is not RentalRequestStatus.APPROVED:
                raise RentalRequestNotApproved()

            rate = uow.fleet.get_daily_rate(request.car_id)
            if rate is None:
                raise CarNotFound()
            if not rate.is_finite() or not 0 <= rate <= _MAX_PRICE:
                raise InvalidRentalPrice()

            days = billable_days(request.requested_start_at, request.requested_end_at)
            total_cost = rate * days
            if total_cost > _MAX_PRICE:
                raise InvalidRentalPrice()

            rental_id = uuid4()
            rental = Rental(
                id=rental_id,
                request_id=request.id,
                client_id=request.client_id,
                car_id=request.car_id,
                pickup_location_id=request.pickup_location_id,
                return_location_id=request.return_location_id,
                contract_number=f"R-{rental_id.hex}",
                start_date=request.requested_start_at,
                end_date=request.requested_end_at,
                daily_rate_at_booking=rate.quantize(_CENT),
                total_cost=total_cost.quantize(_CENT),
                status=RentalStatus.DRAFT,
                created_at=datetime.now(UTC),
            )
            uow.rentals.add(rental)
            uow.commit()
            return rental, True

    def get(self, current: CurrentUserContext, rental_id: UUID) -> Rental:
        with self._uow as uow:
            return self._get_accessible_rental(uow, current, rental_id)

    def download_contract(
        self,
        current: CurrentUserContext,
        rental_id: UUID,
        get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[str, bytes]:
        document: RentalContractDetails | str | None
        with self._uow as uow:
            rental = self._get_accessible_rental(uow, current, rental_id)
            if rental.status is RentalStatus.DRAFT:
                document = uow.rentals.get_contract_details(rental.id)
            else:
                document = uow.rentals.get_contract_file_key(rental.id)

        if not document:
            raise RentalContractUnavailable()
        if isinstance(document, str):
            try:
                storage = get_storage()
                metadata = storage.get_metadata(document)
                if metadata is None or not 0 < metadata.size_bytes <= MAX_DOCUMENT_BYTES:
                    raise RentalContractUnavailable()
                content = storage.get(document)
            except ObjectStorageUnavailable:
                raise ObjectStorageUnavailable() from None
        else:
            content = render_pdf(rental_contract_template, 1, (rental, document))

        if upload_content_type(content, UploadPurpose.SIGNED_CONTRACT) != PDF_MEDIA_TYPE:
            raise RentalContractUnavailable()
        return rental.contract_number, content

    @staticmethod
    def _get_accessible_rental(
        uow: UnitOfWorkABC, current: CurrentUserContext, rental_id: UUID,
    ) -> Rental:
        client_id = None
        if "admin" not in current.roles:
            client_id = current.client_id
            if client_id is None:
                raise ClientApprovalRequired()

        rental = uow.rentals.get_by_id(rental_id, client_id=client_id)
        if rental is None:
            raise RentalNotFound()
        return rental
