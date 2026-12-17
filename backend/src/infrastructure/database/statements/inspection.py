from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import insert, select

from backend.src.domain import inspection
from backend.src.infrastructure.database.models.inspection import Inspection
from backend.src.infrastructure.database.models.inspection_photo import InspectionPhoto


def create_inspection_statement(value: inspection.Inspection):
    return insert(Inspection).values(**asdict(value))


def create_inspection_photos_statement():
    return insert(InspectionPhoto)


def inspection_stage_exists_statement(rental_id: UUID, inspection_type: inspection.InspectionType):
    matching = select(Inspection.id).where(
        Inspection.rental_id == rental_id, Inspection.inspection_type == inspection_type,
    )
    return select(matching.exists())


def inspection_stage_mileage_statement(rental_id: UUID, inspection_type: inspection.InspectionType, inspected_at: datetime):
    return select(Inspection.mileage).where(
        Inspection.rental_id == rental_id, Inspection.inspection_type == inspection_type,
        Inspection.inspected_at == inspected_at,
    ).limit(2)


def inspection_documents_statement(rental_id: UUID):
    return (
        select(Inspection.id, Inspection.inspection_type, Inspection.act_file_url.is_not(None), InspectionPhoto.id)
        .outerjoin(InspectionPhoto, InspectionPhoto.inspection_id == Inspection.id)
        .where(Inspection.rental_id == rental_id)
        .order_by(Inspection.inspected_at, Inspection.id, InspectionPhoto.id)
    )


def inspection_act_key_statement(rental_id: UUID, inspection_id: UUID):
    return select(Inspection.act_file_url).where(Inspection.rental_id == rental_id, Inspection.id == inspection_id)


def inspection_photo_key_statement(rental_id: UUID, inspection_id: UUID, photo_id: UUID):
    return (
        select(InspectionPhoto.file_url)
        .join(Inspection, Inspection.id == InspectionPhoto.inspection_id)
        .where(Inspection.rental_id == rental_id, Inspection.id == inspection_id, InspectionPhoto.id == photo_id)
    )
