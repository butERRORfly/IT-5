from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from backend.src.domain.inspection import Inspection, InspectionDocuments, InspectionPhoto, InspectionType


class InspectionRepositoryABC(ABC):
    @abstractmethod
    def add(self, inspection: Inspection, photos: list[InspectionPhoto]) -> None: ...

    @abstractmethod
    def has_stage(self, rental_id: UUID, inspection_type: InspectionType) -> bool: ...

    @abstractmethod
    def get_stage_mileage(
            self, rental_id: UUID, inspection_type: InspectionType, inspected_at: datetime,
    ) -> int | None: ...

    @abstractmethod
    def list_documents(self, rental_id: UUID) -> list[InspectionDocuments]: ...

    @abstractmethod
    def get_act_key(self, rental_id: UUID, inspection_id: UUID) -> str | None: ...

    @abstractmethod
    def get_photo_key(self, rental_id: UUID, inspection_id: UUID, photo_id: UUID) -> str | None: ...
