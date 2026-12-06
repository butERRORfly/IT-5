import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from src.modules.rental_operations.adapters.payments_mock import RentalPaymentsMock
from src.modules.rental_operations.application.payment_records import Payment, PaymentNotConfirmed, PaymentStatus
from src.shared.adapters.files.mock import LocalFileStoreMock
from src.shared.application.file_store import InvalidUpload, StorageUnavailable


class FileStoreMockTests(unittest.TestCase):
    def test_prepared_upload_is_scoped_to_owner_and_purpose(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory)
            store = LocalFileStoreMock(path)
            upload = store.register_upload(b"inspection photo", owner_id=10, purpose="inspection_photo")
            with self.assertRaises(InvalidUpload):
                store.prepare_upload(upload, actor=11, purpose="inspection_photo")
            with self.assertRaises(InvalidUpload):
                store.prepare_upload(upload, actor=10, purpose="receipt")
            key = store.prepare_upload(upload, actor=10, purpose="inspection_photo")
            with LocalFileStoreMock(path).open(key) as file:
                self.assertEqual(file.read(), b"inspection photo")
            with self.assertRaises(ValueError):
                store.open("../secret")

    def test_next_write_can_fail_and_be_retried(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory)
            store = LocalFileStoreMock(path)
            store.fail_next_write()
            with self.assertRaises(StorageUnavailable):
                store.store_generated_document(b"receipt", "receipt")
            self.assertEqual(list(path.iterdir()), [])
            key = store.store_generated_document(b"receipt", "receipt")
            with store.open(key) as file:
                self.assertEqual(file.read(), b"receipt")


class RentalPaymentsMockTests(unittest.TestCase):
    def test_pending_and_failed_attempts_do_not_confirm_a_rental(self) -> None:
        payments = RentalPaymentsMock(
            Payment(1, 10, Decimal("6000.00"), PaymentStatus.PENDING),
            Payment(2, 10, Decimal("6000.00"), PaymentStatus.FAILED),
            Payment(3, 11, Decimal("5000.00"), PaymentStatus.CONFIRMED),
        )
        with self.assertRaises(PaymentNotConfirmed):
            payments.get_confirmed_payment(10)
        self.assertEqual(payments.get_confirmed_payment(11).amount, Decimal("5000.00"))

    def test_receipt_is_attached_once_to_the_existing_attempt(self) -> None:
        original = Payment(1, 10, Decimal("6000.00"), PaymentStatus.CONFIRMED)
        payments = RentalPaymentsMock(original)
        saved = payments.attach_receipt(1, "first-key")
        self.assertEqual(payments.attach_receipt(1, "other-key"), saved)
        self.assertEqual(payments.get_confirmed_payment(10).receipt_file_url, "first-key")
        self.assertEqual(saved.id, original.id)
