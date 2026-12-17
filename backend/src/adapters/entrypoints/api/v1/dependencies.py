from datetime import timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.errors import AdminRequired, SessionRequired
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.rental_request import ClientApprovalRequired
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.create_upload import CreateUpload
from backend.src.application.services.fleet import FleetService
from backend.src.application.services.get_current_user import CurrentUserContext, GetCurrentUser
from backend.src.application.services.login_user import LoginUser
from backend.src.application.services.logout_user import LogoutUser
from backend.src.application.services.payment import PaymentService
from backend.src.application.services.register_user import RegisterUser
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.application.services.rental import RentalService
from backend.src.application.services.rental_closing import RentalClosingService
from backend.src.application.services.rental_operation import RentalOperationService
from backend.src.application.services.rental_request import RentalRequestService
from backend.src.application.services.statistics import StatisticsService
from backend.src.application.services.submit_registration_request import SubmitRegistrationRequest
from backend.src.core.config import settings
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import SESSION_COOKIE_NAME
from backend.src.infrastructure.database.postgres import session_factory
from backend.src.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from backend.src.infrastructure.storage.s3 import S3ObjectStorage
from backend.src.infrastructure.utils.password_hasher import ArgonPasswordHasherABC
from backend.src.infrastructure.utils.payment_http import HttpPaymentProvider
from backend.src.infrastructure.utils.payment_receipt_pdf import ReportLabPaymentReceiptRenderer
from backend.src.infrastructure.utils.rental_contract_pdf import ReportLabRentalContractRenderer


def get_register_user() -> RegisterUser:
    return RegisterUser(
        uow=SqlAlchemyUnitOfWork(session_factory),
        password_hasher=ArgonPasswordHasherABC(),
    )


def get_login_user() -> LoginUser:
    return LoginUser(
        uow=SqlAlchemyUnitOfWork(session_factory),
        password_hasher=ArgonPasswordHasherABC(),
        session_ttl=timedelta(seconds=settings.session_ttl_seconds),
    )


def get_logout_user() -> LogoutUser:
    return LogoutUser(SqlAlchemyUnitOfWork(session_factory))


def get_current_user_or_none(request: Request) -> User | None:
    current = get_current_session_or_none(request)
    return current[0] if current else None


def get_current_session_or_none(request: Request) -> tuple[User, UUID] | None:
    service = GetCurrentUser(SqlAlchemyUnitOfWork(session_factory))
    return service.execute_with_session(request.cookies.get(SESSION_COOKIE_NAME))


def get_required_session(request: Request) -> tuple[User, UUID]:
    current = get_current_session_or_none(request)
    if current is None:
        raise SessionRequired()
    return current


def get_required_user_context(request: Request) -> CurrentUserContext:
    service = GetCurrentUser(SqlAlchemyUnitOfWork(session_factory))
    current = service.execute_with_context(request.cookies.get(SESSION_COOKIE_NAME))
    if current is None:
        raise SessionRequired()
    return current


def require_client(
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
) -> UUID:
    if current.client_id is None:
        raise ClientApprovalRequired()
    return current.client_id


def require_session_csrf(
        request: Request,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
) -> None:
    require_csrf(request, current.session_id)


def has_admin_role(user_id: UUID) -> bool:
    with SqlAlchemyUnitOfWork(session_factory) as uow:
        return "admin" in uow.users.get_role_codes(user_id)


def get_admin_session(
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
) -> tuple[User, UUID]:
    if not has_admin_role(session[0].id):
        raise AdminRequired()
    return session


def get_registration_review_service() -> RegistrationReviewService:
    return RegistrationReviewService(SqlAlchemyUnitOfWork(session_factory))


def get_statistics_service() -> StatisticsService:
    return StatisticsService(SqlAlchemyUnitOfWork(session_factory))


def get_payment_service() -> PaymentService:
    return PaymentService(
        uow=SqlAlchemyUnitOfWork(session_factory),
        provider=HttpPaymentProvider(settings.payment_provider_url, settings.payment_provider_timeout_seconds),
    )


def get_fleet_service() -> FleetService:
    return FleetService(SqlAlchemyUnitOfWork(session_factory))


def get_rental_service() -> RentalService:
    return RentalService(
        uow=SqlAlchemyUnitOfWork(session_factory),
        contract_renderer=ReportLabRentalContractRenderer(),
    )


def get_rental_request_service() -> RentalRequestService:
    return RentalRequestService(SqlAlchemyUnitOfWork(session_factory))


def get_rental_operation_service() -> RentalOperationService:
    return RentalOperationService(SqlAlchemyUnitOfWork(session_factory))


def get_rental_closing_service() -> RentalClosingService:
    return RentalClosingService(SqlAlchemyUnitOfWork(session_factory), ReportLabPaymentReceiptRenderer())


def get_registration_storage() -> S3ObjectStorage:
    secret = settings.s3_secret_access_key
    if not settings.s3_endpoint_url or not settings.s3_access_key_id or not secret:
        raise ObjectStorageUnavailable()
    return S3ObjectStorage(
        endpoint_url=settings.s3_endpoint_url,
        bucket=settings.s3_bucket,
        access_key_id=settings.s3_access_key_id,
        secret_access_key=secret.get_secret_value(),
    )


def get_submit_registration_request(
        storage: Annotated[ObjectStorageABC, Depends(get_registration_storage)],
) -> SubmitRegistrationRequest:
    return SubmitRegistrationRequest(SqlAlchemyUnitOfWork(session_factory), storage)


def get_create_upload(
        storage: Annotated[ObjectStorageABC, Depends(get_registration_storage)],
) -> CreateUpload:
    return CreateUpload(storage)
