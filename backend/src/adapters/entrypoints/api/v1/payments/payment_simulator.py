from contextlib import asynccontextmanager, closing
from enum import StrEnum
from sqlite3 import Connection, connect
from time import sleep
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException

from backend.src.domain.payment import PaymentStatus
from backend.src.infrastructure.constants.constants import (
    PAYMENT_SIMULATOR_DB_PATH,
    PAYMENT_SIMULATOR_MODE,
    PAYMENT_SIMULATOR_RESPONSE_DELAY_SECONDS,
)
from backend.src.infrastructure.utils.payment_http import (
    OPERATION_NOT_FOUND,
    PaymentOrderSchema,
    PaymentResultSchema,
)


class SimulatorMode(StrEnum):
    SUCCESS = "success"
    DECLINE = "decline"
    TIMEOUT = "timeout"


_MODE = SimulatorMode(PAYMENT_SIMULATOR_MODE)
_RESPONSE_DELAY = float(PAYMENT_SIMULATOR_RESPONSE_DELAY_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    PAYMENT_SIMULATOR_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(PAYMENT_SIMULATOR_DB_PATH)) as database, database:
        database.execute("""
            CREATE TABLE IF NOT EXISTS operations (
                attempt_id TEXT PRIMARY KEY NOT NULL,
                result TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Имитатор оплаты", lifespan=lifespan)


@app.post("/payments", summary="Обработка платёжного поручения имитатором", response_model=PaymentResultSchema)
def submit_payment(order: PaymentOrderSchema) -> PaymentResultSchema:
    with closing(connect(PAYMENT_SIMULATOR_DB_PATH)) as database, database:
        database.execute("BEGIN IMMEDIATE")
        stored = _get_result(database, order.attempt_id)
        if stored is not None:
            if stored.to_order() != order.to_order():
                raise HTTPException(409, "PAYMENT_OPERATION_DETAILS_MISMATCH")
            return stored

        result = PaymentResultSchema(
            **order.model_dump(),
            status=PaymentStatus.FAILED if _MODE is SimulatorMode.DECLINE else PaymentStatus.CONFIRMED,
            external_transaction_id=f"sim-{uuid4().hex}",
        )
        database.execute(
            "INSERT INTO operations (attempt_id, result) VALUES (?, ?)",
            (str(order.attempt_id), result.model_dump_json()),
        )

    if _MODE is SimulatorMode.TIMEOUT:
        sleep(_RESPONSE_DELAY)
    return result


@app.get("/payments/{attempt_id}", summary="Результат операции в имитаторе", response_model=PaymentResultSchema)
def get_payment(attempt_id: UUID) -> PaymentResultSchema:
    with closing(connect(PAYMENT_SIMULATOR_DB_PATH)) as database:
        result = _get_result(database, attempt_id)
    if result is None:
        raise HTTPException(404, OPERATION_NOT_FOUND)
    return result


def _get_result(database: Connection, attempt_id: UUID) -> PaymentResultSchema | None:
    row = database.execute(
        "SELECT result FROM operations WHERE attempt_id = ?", (str(attempt_id),),
    ).fetchone()
    return PaymentResultSchema.model_validate_json(row[0]) if row is not None else None
