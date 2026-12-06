"""Fixture loader for a migrated PostgreSQL database dedicated to testing."""

import json
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from src.infra.db.postgres import build_engine, build_session_factory


def require_test_database(database_url: str) -> None:
    url = make_url(database_url)
    if url.get_backend_name() != "postgresql" or not (url.database or "").endswith("_test"):
        raise ValueError("Use a dedicated PostgreSQL database with a name ending in _test")


def seed(session: Session) -> dict:
    namespace = uuid4().hex[:12]

    def insert(sql, **params):
        return session.execute(text(sql), params).scalar_one()

    admin = insert(
        "INSERT INTO users (login, password_hash, status) VALUES (:login, '!fixture', 'active') RETURNING id",
        login=f"artem-admin-{namespace}",
    )
    session.execute(text("INSERT INTO user_roles SELECT :id, id FROM roles WHERE code = 'admin'"), {"id": admin})
    clients = []
    for suffix in ("owner", "other"):
        login = f"artem-{suffix}-{namespace}"
        user = insert(
            "INSERT INTO users (login, password_hash, status) VALUES (:login, '!fixture', 'active') RETURNING id",
            login=login,
        )
        request = insert("""
            INSERT INTO registration_requests
                (user_id, full_name, passport_number, driver_license, phone, status, reviewed_at, reviewed_by_user_id)
            VALUES (:user, 'Synthetic client', :login, :login, '000', 'approved', now(), :admin) RETURNING id
        """, user=user, login=login, admin=admin)
        client = insert("""
            INSERT INTO clients (user_id, registration_request_id, full_name, passport_number, driver_license, phone)
            VALUES (:user, :request, 'Synthetic client', :login, :login, '000') RETURNING id
        """, user=user, request=request, login=login)
        session.execute(text("INSERT INTO user_roles SELECT :id, id FROM roles WHERE code = 'client'"), {"id": user})
        clients.append({"user_id": user, "client_id": client})
    pickup, destination = [
        insert("INSERT INTO locations (name, address) VALUES (:name, 'Synthetic address') RETURNING id",
               name=f"{name}-{namespace}")
        for name in ("Test pickup", "Test return")
    ]
    start = datetime.now(UTC)
    cases = {}
    for index, (case, status, amount) in enumerate((
        ("paid", "confirmed", "6000.00"),
        ("pending", "pending", "6000.00"),
        ("underpaid", "confirmed", "5000.00"),
    )):
        car = insert("""
            INSERT INTO cars (vin, brand, model, license_plate, daily_rate, status, current_location_id)
            VALUES (:vin, 'Test', 'Fixture', :plate, 3000, 'available', :pickup) RETURNING id
        """, vin=f"TEST{namespace.upper()}{index}", plate=f"T{namespace}{index}", pickup=pickup)
        terms = {
            "client": clients[0]["client_id"], "car": car, "pickup": pickup,
            "destination": destination, "start": start, "end": start + timedelta(days=2),
        }
        request = insert("""
            INSERT INTO rental_requests
                (client_id, car_id, pickup_location_id, return_location_id, requested_start_at, requested_end_at, status, reviewed_at)
            VALUES (:client, :car, :pickup, :destination, :start, :end, 'approved', now()) RETURNING id
        """, **terms)
        rental = insert("""
            INSERT INTO rentals (request_id, client_id, car_id, pickup_location_id, return_location_id, contract_number,
                                 start_date, end_date, daily_rate_at_booking, total_cost, status, signed_at)
            VALUES (:request, :client, :car, :pickup, :destination, :number, :start, :end,
                    3000, 6000, :status, now()) RETURNING id
        """, **terms, request=request, number=f"TEST-{namespace}-{index}",
            status="reserved" if status == "pending" else "confirmed")
        payment = insert("""
            INSERT INTO payments (rental_id, amount, payment_method, status, external_transaction_id, confirmed_at)
            VALUES (:rental, CAST(:amount AS numeric), 'mock', :status, :external, :confirmed_at) RETURNING id
        """, rental=rental, amount=amount, status=status,
            external=f"MOCK-{namespace}-{index}" if status == "confirmed" else None,
            confirmed_at=start if status == "confirmed" else None)
        cases[case] = {"car_id": car, "rental_id": rental, "payment_id": payment}
    return {
        "admin_user_id": admin, "owner": clients[0], "other_client": clients[1],
        "pickup_location_id": pickup, "return_location_id": destination, "cases": cases,
    }


def main() -> None:
    url = os.environ.get("TEST_DATABASE_URL", "")
    require_test_database(url)
    engine = build_engine(url)
    try:
        with build_session_factory(engine).begin() as session:
            fixtures = seed(session)
        print(json.dumps(fixtures, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
