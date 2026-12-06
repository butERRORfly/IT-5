import os
import unittest
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.dev.seed_artem import require_test_database, seed
from src.infra.db.postgres import build_engine, build_session_factory
from src.infra.db.models import Car, CarInspection, InspectionPhoto
from src.infra.db.repositories.rental_operations.payments import PostgresRentalPayments
from src.infra.db.unit_of_work import PostgresUnitOfWork
from src.modules.rental_operations.application.payment_records import PaymentNotConfirmed

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
TABLES = {
    "users", "roles", "user_roles", "user_sessions", "registration_requests", "registration_documents",
    "clients", "locations", "cars", "car_documents", "car_disposals", "car_inspections",
    "rental_requests", "rental_statuses", "rentals", "payments", "inspections", "inspection_photos", "audit_log",
}


@unittest.skipUnless(TEST_DATABASE_URL, "TEST_DATABASE_URL is required for PostgreSQL integration tests")
class DatabaseScaffoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_test_database(TEST_DATABASE_URL)
        cls.engine = build_engine(TEST_DATABASE_URL)
        cls.addClassCleanup(cls.engine.dispose)
        cls.uow = PostgresUnitOfWork(build_session_factory(cls.engine))

    def test_schema_and_initial_dictionaries(self):
        self.assertEqual(set(inspect(self.engine).get_table_names()) - {"alembic_version"}, TABLES)
        with self.uow.transaction() as session:
            roles = set(session.scalars(text("SELECT code FROM roles")))
            statuses = set(session.scalars(text("SELECT code FROM rental_statuses")))
        self.assertEqual(roles, {"admin", "client"})
        self.assertEqual(statuses, {"draft", "reserved", "confirmed", "active", "completed", "cancelled"})

    def test_fleet_constraints(self):
        with self.engine.connect() as connection:
            outer = connection.begin()
            sessions = sessionmaker(connection, join_transaction_mode="create_savepoint")
            with sessions.begin() as session:
                data = seed(session)
                car = session.get(Car, data["cases"]["paid"]["car_id"])

                def duplicate(vin, plate):
                    return Car(vin=vin, license_plate=plate, brand="Test", model="Fixture",
                               daily_rate=car.daily_rate, status="maintenance")

                cases = [
                    (duplicate(car.vin, "OTHER"), "23505", "uq_cars_vin"),
                    (duplicate("T" * 17, car.license_plate), "23505", "uq_cars_license_plate"),
                    (CarInspection(car_id=car.id, inspected_at=datetime.now(UTC), mileage=-1,
                                   condition_description="Test", result="passed"), "23514", None),
                    (InspectionPhoto(inspection_id=-1, file_url="test"), "23503", None),
                ]
                for row, code, constraint in cases:
                    with self.subTest(code=code, constraint=constraint):
                        with self.assertRaises(IntegrityError) as failure, session.begin_nested():
                            session.add(row)
                            session.flush()
                        self.assertEqual(failure.exception.orig.sqlstate, code)
                        if constraint:
                            self.assertEqual(failure.exception.orig.diag.constraint_name, constraint)
            outer.rollback()

    def test_locked_operation_scopes_actor_payment_and_rollback(self):
        with self.engine.connect() as connection:
            outer = connection.begin()
            uow = PostgresUnitOfWork(sessionmaker(connection, join_transaction_mode="create_savepoint"))
            with uow.transaction() as session:
                data = seed(session)
            paid = data["cases"]["paid"]
            actor = data["admin_user_id"]
            with self.assertRaisesRegex(RuntimeError, "cancel"):
                with uow.locked_operation(paid["rental_id"], actor_user_id=actor) as operation:
                    self.assertEqual(operation.rental.car_id, paid["car_id"])
                    self.assertEqual(operation.rental.rental_status, "confirmed")
                    self.assertEqual(operation.rental.inspection_stages, frozenset())
                    operation.payments.attach_receipt(paid["payment_id"], "discard")
                    raise RuntimeError("cancel")
            with uow.locked_operation(paid["rental_id"], actor_user_id=actor, request_id="step-one") as operation:
                self.assertIsNone(operation.payments.get_confirmed_payment(paid["rental_id"]).receipt_file_url)
                operation.payments.attach_receipt(paid["payment_id"], "saved")
            with uow.transaction() as session:
                events = session.execute(text("""
                    SELECT actor_user_id, new_data FROM audit_log
                    WHERE table_name='payments' AND record_id=:id AND operation='UPDATE'
                """), {"id": paid["payment_id"]}).all()
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].actor_user_id, actor)
                self.assertEqual(events[0].new_data["_context"]["request_id"], "step-one")
            outer.rollback()

    def test_fixtures_receipt_and_audit_rollback_together(self):
        with self.assertRaisesRegex(RuntimeError, "rollback fixture"):
            with self.uow.transaction(request_id="artem-db-test") as session:
                fixtures = seed(session)
                cases = fixtures["cases"]
                paid = cases["paid"]
                repo = PostgresRentalPayments(session)
                self.assertEqual(repo.get_confirmed_payment(paid["rental_id"]).amount, Decimal("6000.00"))
                self.assertEqual(repo.get_confirmed_payment(cases["underpaid"]["rental_id"]).amount, Decimal("5000.00"))
                with self.assertRaises(PaymentNotConfirmed):
                    repo.get_confirmed_payment(cases["pending"]["rental_id"])
                repo.attach_receipt(paid["payment_id"], "first-receipt")
                self.assertEqual(repo.attach_receipt(paid["payment_id"], "other-receipt").receipt_file_url, "first-receipt")
                events = session.execute(text("""
                    SELECT operation, new_data FROM audit_log
                    WHERE table_name = 'payments' AND record_id = :id ORDER BY id
                """), {"id": paid["payment_id"]}).all()
                self.assertEqual([event.operation for event in events], ["INSERT", "UPDATE"])
                self.assertEqual(events[1].new_data["_context"]["request_id"], "artem-db-test")
                self.assertNotIn("receipt_file_url", events[1].new_data)
                raise RuntimeError("rollback fixture")
        with self.uow.transaction() as session:
            params = {"id": paid["payment_id"]}
            self.assertIsNone(session.scalar(text("SELECT id FROM payments WHERE id = :id"), params))
            self.assertIsNone(session.scalar(text(
                "SELECT id FROM audit_log WHERE table_name = 'payments' AND record_id = :id",
            ), params))
