from dataclasses import asdict
from datetime import datetime
from itertools import groupby
from uuid import UUID

from sqlalchemy.orm import Session

from backend.src.application.ports.inspection_repository import InspectionRepositoryABC
from backend.src.domain.fleet import CarInspectionResult
from backend.src.domain.inspection import Inspection, InspectionDocuments, InspectionPhoto, InspectionType
from backend.src.infrastructure.database.statements.inspection import (
    create_inspection_photos_statement,
    create_inspection_statement,
    inspection_act_key_statement,
    inspection_documents_statement,
    inspection_photo_key_statement,
    inspection_stage_exists_statement,
    inspection_stage_statement,
)


class PostgresInspectionRepository(InspectionRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, inspection: Inspection, photos: list[InspectionPhoto]) -> None:
        self._session.execute(create_inspection_statement(inspection))
        self._session.execute(create_inspection_photos_statement(), [asdict(photo) for photo in photos])

    def has_stage(self, rental_id: UUID, inspection_type: InspectionType) -> bool:
        statement = inspection_stage_exists_statement(rental_id, inspection_type)
        return self._session.execute(statement).scalar_one()

    def get_stage(
            self, rental_id: UUID, inspection_type: InspectionType, inspected_at: datetime,
    ) -> Inspection | None:
        rows = self._session.scalars(inspection_stage_statement(rental_id, inspection_type, inspected_at)).all()
        if len(rows) != 1:
            return None
        row = rows[0]
        return Inspection(
            row.id, row.rental_id, InspectionType(row.inspection_type), row.inspected_at,
            row.mileage, row.condition_description, CarInspectionResult(row.result), row.act_file_url,
        )

    def list_documents(self, rental_id: UUID) -> list[InspectionDocuments]:
        rows = self._session.execute(inspection_documents_statement(rental_id))
        return [
            InspectionDocuments(
                inspection_id, InspectionType(inspection_type), has_act,
                tuple(photo_id for _, _, _, photo_id in group if photo_id is not None),
            )
            for (inspection_id, inspection_type, has_act), group in groupby(rows, key=lambda row: tuple(row[:3]))
        ]

    def get_act_key(self, rental_id: UUID, inspection_id: UUID) -> str | None:
        return self._session.scalars(inspection_act_key_statement(rental_id, inspection_id)).one_or_none()

    def get_photo_key(self, rental_id: UUID, inspection_id: UUID, photo_id: UUID) -> str | None:
        statement = inspection_photo_key_statement(rental_id, inspection_id, photo_id)
        return self._session.scalars(statement).one_or_none()
