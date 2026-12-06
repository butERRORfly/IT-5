import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

from src.bootstrap import build_services
from src.config import Settings
from src.dev.seed_artem import require_test_database, seed
from src.infra.db.postgres import build_engine
from src.main import create_app
from src.shared.adapters.http.actor import Actor, get_actor


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Requires PostgreSQL")
class FleetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = os.environ["TEST_DATABASE_URL"]
        require_test_database(url)
        schema = "test_fleet_" + uuid4().hex
        engine = build_engine(url)
        cls.addClassCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.execute(text(f"CREATE SCHEMA {schema}"))

        def drop_fixture_schema():
            with engine.begin() as conn:
                conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))

        cls.addClassCleanup(drop_fixture_schema)
        scoped = make_url(url).update_query_dict({"options": f"-csearch_path={schema}"}).render_as_string(hide_password=False)
        with patch.dict(os.environ, DATABASE_URL=scoped):
            command.upgrade(Config(str(Path(__file__).resolve().parents[2] / "alembic.ini")), "head")
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.services = build_services(Settings(scoped, Path(temp.name)))
        cls.files_path = Path(temp.name)
        cls.addClassCleanup(cls.services.close)

    def setUp(self):
        with self.services.uow.transaction() as session:
            self.fixture = seed(session)
        self.admin = Actor(self.fixture["admin_user_id"], frozenset({"admin"}))
        self.app = create_app(services=self.services)
        self.app.dependency_overrides[get_actor] = lambda: self.admin
        self.api = self.enterContext(TestClient(self.app))
        self.base = "/api/v1/admin/cars"

    def upload(self, purpose):
        response = self.api.post("/api/v1/uploads", data={"purpose": purpose}, files={"file": ("sample.pdf", b"sample")})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["upload_id"]

    def car_input(self):
        return dict(vin=("AAA" + uuid4().hex[:14]).replace("0", "1"), brand="Test", model="Sample",
                    license_plate=uuid4().hex[:10], daily_rate="3000.00", current_location_id=self.fixture["pickup_location_id"],
                    documents=[{"document_type": kind, "upload_id": self.upload(kind)} for kind in ("sts", "pts", "insurance")])

    def test_registration_documents_and_permissions(self):
        self.assertIn(self.fixture["return_location_id"], [item["id"] for item in self.api.get("/api/v1/locations").json()])
        data = self.car_input()
        expanded_plate = self.api.post(self.base, json=data | {"license_plate": "ß" * 20})
        self.assertEqual(expanded_plate.status_code, 422)
        self.assertEqual(self.api.post(self.base, json=data | {"documents": []}).status_code, 422)
        foreign = self.services.files.register_upload(b"other", owner_id=self.fixture["owner"]["user_id"], purpose="insurance")
        documents = [*data["documents"][:2], data["documents"][2] | {"upload_id": foreign}]
        before = set(self.files_path.iterdir())
        self.assertEqual(self.api.post(self.base, json=data | {"documents": documents}).status_code, 422)
        self.assertEqual(set(self.files_path.iterdir()), before)
        response = self.api.post(self.base, json=data)
        self.assertEqual(response.status_code, 201, response.text)
        car = response.json()
        self.assertEqual((car["vin"], car["status"], car["daily_rate"]), (data["vin"].upper(), "maintenance", "3000.00"))
        url = car["documents"][0]["download_url"]
        self.assertEqual(self.api.get(url).content, b"sample")
        before = set(self.files_path.iterdir())
        for field, replacement, code in (("license_plate", "NEWPLATE", "VIN_ALREADY_EXISTS"),
                                         ("vin", "Z" * 17, "PLATE_ALREADY_EXISTS")):
            duplicate = self.api.post(self.base, json=data | {field: replacement})
            self.assertEqual((duplicate.status_code, duplicate.json()["code"]), (409, code))
        self.assertEqual(set(self.files_path.iterdir()), before)
        response = self.api.patch(f"{self.base}/{car['id']}", json={"current_location_id": self.fixture["return_location_id"]})
        self.assertEqual(response.json()["current_location_id"], self.fixture["return_location_id"])
        self.app.dependency_overrides[get_actor] = lambda: Actor(self.fixture["owner"]["user_id"], frozenset({"client"}),
                                                                client_id=self.fixture["owner"]["client_id"])
        self.assertEqual(self.api.get(url).status_code, 403)
        self.assertEqual(self.api.get("/api/v1/locations").status_code, 200)
        self.app.dependency_overrides.clear()
        self.assertEqual(self.api.get(url).status_code, 401)

    def test_inspection_disposal_and_history(self):
        for kind, status in (("write_off", "written_off"), ("sale", "sold")):
            car = self.api.post(self.base, json=self.car_input()).json()
            path = f"{self.base}/{car['id']}"
            for result, expected in (("passed", "available"), ("needs_repair", "maintenance"), ("unfit", "maintenance")):
                response = self.api.post(path + "/inspections", json={
                    "inspected_at": "2026-12-07T12:00:00Z", "mileage": 1000, "condition_description": "Test", "result": result,
                })
                self.assertEqual(response.json()["car_status"], expected)
            outdated = self.api.post(path + "/inspections", json={
                "inspected_at": "2026-12-06T12:00:00Z", "mileage": 1000, "condition_description": "Test", "result": "passed",
            })
            self.assertEqual((outdated.status_code, outdated.json()["code"]), (409, "OUTDATED_INSPECTION"))
            self.assertEqual(self.api.get(path).json()["status"], "maintenance")
            body = {"disposal_type": kind, "decision_date": "2026-12-07", "reason": "Test", "document_upload_id": self.upload("disposal")}
            self.assertEqual(self.api.post(path + "/disposal", json=body).json()["car_status"], status)
            self.assertEqual(self.api.post(path + "/disposal", json=body).status_code, 409)
            history = self.api.get(path).json()
            self.assertEqual((len(history["inspections"]), len(history["disposals"]), len(history["documents"])), (3, 1, 3))

    def test_existing_obligations_and_competing_reservation(self):
        case = self.fixture["cases"]["paid"]
        path = f"{self.base}/{case['car_id']}/disposal"
        body = {"disposal_type": "sale", "decision_date": "2026-12-07", "reason": "Test", "document_upload_id": self.upload("disposal")}
        for state in ("reserved", "confirmed", "active", "draft"):
            with self.services.uow.transaction() as session:
                session.execute(text("UPDATE rentals SET status=:state WHERE id=:id"), {"state": state, "id": case["rental_id"]})
            if state != "draft":
                self.assertEqual(self.api.post(path, json=body).status_code, 409)
        start = Barrier(2, timeout=10)

        def reserve():
            # Simulate the booking module using its shared car lock in a separate transaction.
            with self.services.uow.fleet(self.admin.user_id) as repo:
                start.wait()
                car = repo.car(case["car_id"], lock=True)
                if car["status"] != "available":
                    return False
                repo.session.execute(text("UPDATE rentals SET status='reserved' WHERE id=:id"), {"id": case["rental_id"]})
                return True

        with ThreadPoolExecutor(max_workers=1) as pool:
            reserved = pool.submit(reserve)
            start.wait()
            response = self.api.post(path, json=body)
            self.assertIn(response.status_code, (201, 409))
            self.assertEqual(reserved.result(), response.status_code == 409)
        with self.services.uow.fleet(self.admin.user_id) as repo:
            car = repo.car(case["car_id"])
            self.assertEqual(bool(repo.obligations(car["id"])), car["status"] == "available")
