from decimal import Decimal
from http.client import HTTPException, HTTPResponse
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.src.application.exceptions.payment import PaymentProviderUnavailable
from backend.src.application.ports.payment_provider import (
    PAYMENT_CURRENCY,
    PaymentOrder,
    PaymentProviderABC,
    PaymentResult,
)
from backend.src.domain.payment import PaymentMethod, PaymentStatus
from backend.src.infrastructure.constants.constants import CENT

OPERATION_NOT_FOUND = "PAYMENT_OPERATION_NOT_FOUND"


class PaymentOrderSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attempt_id: UUID
    rental_id: UUID
    amount: str = Field(pattern=r"^[0-9]{1,10}\.[0-9]{2}$")
    currency: str = Field(pattern=f"^{PAYMENT_CURRENCY}$")
    payment_method: PaymentMethod

    @classmethod
    def from_order(cls, order: PaymentOrder) -> "PaymentOrderSchema":
        return cls(
            attempt_id=order.attempt_id,
            rental_id=order.rental_id,
            amount=format(order.amount.quantize(CENT), "f"),
            currency=order.currency,
            payment_method=order.payment_method,
        )

    def to_order(self) -> PaymentOrder:
        return PaymentOrder(
            self.attempt_id, self.rental_id, Decimal(self.amount), self.payment_method, self.currency,
        )


class PaymentResultSchema(PaymentOrderSchema):
    status: PaymentStatus
    external_transaction_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,120}$")

    def to_result(self) -> PaymentResult:
        return PaymentResult(self.to_order(), self.status, self.external_transaction_id)


class HttpPaymentProvider(PaymentProviderABC):
    def __init__(self, base_url: str, timeout_seconds: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._opener = build_opener(ProxyHandler({}))

    def submit(self, order: PaymentOrder) -> PaymentResult:
        body = PaymentOrderSchema.from_order(order).model_dump_json().encode("utf-8")
        request = Request(
            f"{self._base_url}/payments", data=body, headers={"Content-Type": "application/json"},
        )
        with self._open(request) as response:
            return self._read_result(response)

    def get_result(self, attempt_id: UUID) -> PaymentResult | None:
        request = Request(f"{self._base_url}/payments/{attempt_id}")
        try:
            response = self._opener.open(request, timeout=self._timeout_seconds)
        except HTTPError as exc:
            with exc:
                if exc.code == 404 and self._is_missing_operation(exc):
                    return None
            raise PaymentProviderUnavailable() from None
        except (URLError, OSError, HTTPException):
            raise PaymentProviderUnavailable() from None
        with response:
            return self._read_result(response)

    def _open(self, request: Request) -> HTTPResponse:
        try:
            return self._opener.open(request, timeout=self._timeout_seconds)
        except HTTPError as exc:
            exc.close()
            raise PaymentProviderUnavailable() from None
        except (URLError, OSError, HTTPException):
            raise PaymentProviderUnavailable() from None

    @staticmethod
    def _read_result(response: HTTPResponse) -> PaymentResult:
        try:
            return PaymentResultSchema.model_validate_json(response.read(8192)).to_result()
        except (OSError, HTTPException, ValidationError):
            raise PaymentProviderUnavailable() from None

    @staticmethod
    def _is_missing_operation(response: HTTPError) -> bool:
        try:
            return MissingOperationSchema.model_validate_json(response.read(8192)).detail == OPERATION_NOT_FOUND
        except (OSError, HTTPException, ValidationError):
            return False


class MissingOperationSchema(BaseModel):
    detail: str
