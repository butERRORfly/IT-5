from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from datetime import datetime


class FleetError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code = status, code


class FleetRecords(ABC):
    @abstractmethod
    def locations(self) -> list[dict]: ...

    @abstractmethod
    def location_exists(self, location_id: int) -> bool: ...

    @abstractmethod
    def car(self, car_id: int, *, lock: bool = False) -> dict: ...

    @abstractmethod
    def obligations(self, car_id: int) -> list[dict]: ...

    @abstractmethod
    def has_disposal(self, car_id: int) -> bool: ...

    @abstractmethod
    def latest_inspection_at(self, car_id: int) -> datetime | None: ...

    @abstractmethod
    def register(self, fields: dict, documents: list[dict]) -> dict: ...

    @abstractmethod
    def update_car(self, car_id: int, fields: dict) -> dict: ...

    @abstractmethod
    def record_inspection(self, car_id: int, fields: dict) -> int: ...

    @abstractmethod
    def record_disposal(self, car_id: int, fields: dict) -> int: ...

    @abstractmethod
    def history(self, car_id: int) -> dict: ...

    @abstractmethod
    def file_key(self, car_id: int, kind: str, record_id: int) -> str: ...


class FleetUnitOfWork(ABC):
    @abstractmethod
    def fleet(self, actor_user_id: int) -> AbstractContextManager[FleetRecords]: ...
