from enum import StrEnum


class UploadPurpose(StrEnum):
    PASSPORT = "passport"
    DRIVER_LICENSE = "driver_license"
    SIGNED_CONTRACT = "signed_contract"
    CAR_DOCUMENT = "car_document"
    DISPOSAL_DOCUMENT = "disposal_document"
    INSPECTION_ACT = "inspection_act"
    INSPECTION_PHOTO = "inspection_photo"


class GeneratedDocumentPurpose(StrEnum):
    RENTAL_CONTRACT = "rental_contract"
    INSPECTION_ACT = "inspection_act"
    PAYMENT_RECEIPT = "payment_receipt"
