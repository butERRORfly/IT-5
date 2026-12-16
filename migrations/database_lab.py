"""Seed and verify a dedicated PostgreSQL database for the coursework."""

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from hashlib import md5
from pathlib import Path
from statistics import median
from threading import Event
from unittest.mock import Mock
from uuid import UUID, uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from backend.src.application.exceptions.payment import PaymentAlreadyConfirmed, PaymentNotFound
from backend.src.application.exceptions.rental_request import RentalNotFound
from backend.src.application.ports.payment_provider import PaymentProviderABC
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import PaymentService
from backend.src.domain.payment import PaymentMethod, PaymentStatus
from backend.src.domain.user import User, UserStatus
from backend.src.infrastructure.database.statements.statistics import (
    AVAILABLE_CARS, CAR_RANKING, LOCATION_REVENUE, LOYAL_CLIENTS, MONTHLY_REVENUE,
    RENTALS, REQUEST_STATUSES, UNPAID_RENTALS,
)
from backend.src.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher

PERIOD = {
    "period_from": datetime(2025, 1, 1, tzinfo=UTC),
    "period_to": datetime(2025, 2, 1, tzinfo=UTC),
    "limit": 50, "offset": 0, "client_id": None, "status": None, "location_id": None,
    "min_rentals": 1,
}
HISTORY_CUTOFF = datetime(2026, 1, 1, tzinfo=UTC)


def lab_connection(connection):
    name = connection.scalar(text("SELECT current_database()"))
    if not name.startswith("rental_lab_"):
        raise ValueError("Используйте отдельную БД с именем rental_lab_*")


def fixture_id(kind, seed, number):
    return UUID(hex=md5(f"{kind}:{seed}:{number}".encode(), usedforsecurity=False).hexdigest())


def seed_database(engine, args):
    if not (1 <= args.rentals <= 1_000_000 and 1 <= args.cars <= 100_000
            and 1 <= args.clients <= 100_000 and 1 <= args.batch <= 50_000):
        raise ValueError("Проверьте объём, число машин, клиентов и размер пакета")
    seed = str(args.seed)
    last_slot = (args.rentals - 1) // args.cars
    try:
        history_start = min(
            datetime(2025, 1, 15, 9, tzinfo=UTC),
            HISTORY_CUTOFF - timedelta(days=4 * last_slot + 3),
        )
        base_created = min(datetime(2024, 12, 1, tzinfo=UTC), history_start - timedelta(days=45))
    except OverflowError as exc:
        raise ValueError("Увеличьте число автомобилей для заданного количества аренд") from exc
    cipher = get_passport_cipher()
    first_sql, payment_sql = Path(__file__).with_name("lab_seed.sql").read_text(
        encoding="utf-8"
    ).split("-- payment batch")
    first_statement, payment_statement = text(first_sql), text(payment_sql)
    with engine.begin() as conn:
        lab_connection(conn)
        conn.execute(text("SELECT pg_advisory_xact_lock(6307561)"))
        if any(conn.scalar(text(f"SELECT EXISTS (SELECT 1 FROM {table})")) for table in (
            "users", "locations", "cars", "rentals",
        )):
            raise ValueError("Для наполнения требуется новая пустая учебная БД")
        locations = [
            {"id": fixture_id("location",seed,i), "name": name, "address": f"Учебная улица, {i}"}
            for i, name in enumerate(("Центр", "Вокзал", "Север", "Юг"), 1)
        ]
        conn.execute(text("INSERT INTO locations (id,name,address) VALUES (:id,:name,:address)"), locations)
        for start in range(1, args.clients + 1, args.batch):
            clients = []
            for n in range(start, min(start + args.batch, args.clients + 1)):
                number = f"{n:010}"
                clients.append({
                    "user_id": fixture_id("user",seed,n), "request_id": fixture_id("registration",seed,n),
                    "client_id": fixture_id("client",seed,n), "login": f"lab_client_{n}",
                    "name": f"Учебный Клиент {n}", "passport": cipher.encrypt(number),
                    "fingerprint": cipher.fingerprint(number), "license": f"{n+10_000_000:010}",
                    "phone": f"+7900{n:07}",
                    "created": base_created, "approved": base_created + timedelta(days=1),
                })
            conn.execute(text("""
                INSERT INTO users (id,login,password_hash,status,created_at)
                VALUES (:user_id,:login,'!','active',:created)
            """), clients)
            conn.execute(text("""
                INSERT INTO registration_requests
                    (id,user_id,full_name,passport_number,passport_number_fingerprint,driver_license,phone,
                     status,submitted_at,reviewed_at)
                VALUES (:request_id,:user_id,:name,:passport,:fingerprint,:license,:phone,
                        'approved',:created,:approved)
            """), clients)
            conn.execute(text("""
                INSERT INTO clients
                    (id,user_id,registration_request_id,full_name,passport_number,passport_number_fingerprint,
                     driver_license,phone,created_at)
                VALUES (:client_id,:user_id,:request_id,:name,:passport,:fingerprint,:license,:phone,:approved)
            """), clients)
            conn.execute(text("""
                INSERT INTO user_roles (user_id, role_id) SELECT :user_id, id FROM roles WHERE code = 'client'
            """), clients)
        for start in range(1, args.cars + 1, args.batch):
            cars = []
            for n in range(start, min(start + args.batch, args.cars + 1)):
                brand, model = (("Lada","Vesta"), ("Kia","Rio"), ("Renault","Logan"))[(n-1)%3]
                cars.append({
                    "id": fixture_id("car",seed,n), "vin": f"LAB{n:014}", "brand": brand, "model": model,
                    "plate": f"LAB{n:07}", "rate": 1000+n%5*200,
                    "status": "maintenance" if n%10 == 0 else "available",
                    "location": locations[(n-1)%4]["id"],
                    "registered_at": base_created,
                })
            conn.execute(text("""
                INSERT INTO cars (id,vin,brand,model,license_plate,daily_rate,status,current_location_id,registered_at)
                VALUES (:id,:vin,:brand,:model,:plate,:rate,:status,:location,:registered_at)
            """), cars)
        for start in range(1, args.rentals + 1, args.batch):
            parameters = {
                "first": start, "last": min(start+args.batch-1,args.rentals), "seed": seed,
                "shift": args.seed % args.clients, "clients": args.clients, "cars": args.cars,
                "fallback": locations[0]["id"], "history_start": history_start,
            }
            conn.execute(first_statement, parameters)
            conn.execute(payment_statement, parameters)
        if conn.scalar(text("""
            SELECT EXISTS (
                SELECT 1 FROM rentals WHERE greatest(created_at, signed_at, actual_pickup_at,
                    actual_return_at, closed_at, end_date) >= :cutoff
                UNION ALL
                SELECT 1 FROM payments WHERE greatest(created_at, confirmed_at) >= :cutoff
            )
        """), {"cutoff": HISTORY_CUTOFF}):
            raise ValueError("Учебные события выходят за границу исторического периода")
        conn.execute(text("SELECT public.refresh_monthly_revenue()"))
        print("Наполнены таблицы:")
        for table in ("clients", "cars", "rental_requests", "rentals", "payments"):
            print(table, conn.scalar(text(f"SELECT count(*) FROM {table}")))


def rejected(conn, sql, parameters=None, *, constraint=None):
    try:
        with conn.begin_nested():
            conn.execute(text(sql), parameters or {})
    except IntegrityError as exc:
        if constraint is not None:
            assert exc.orig.diag.constraint_name == constraint
        return
    raise AssertionError("СУБД приняла некорректную операцию")


def verify(engine):
    with engine.connect() as conn, conn.begin() as transaction:
        lab_connection(conn)
        if conn.scalar(text("SELECT count(*) FROM rental_requests")) != 12:
            raise ValueError("Для проверки наполните пустую БД через seed --rentals 12 --cars 12 --clients 4")
        counts = conn.execute(REQUEST_STATUSES, PERIOD).mappings().one()
        assert dict(counts) == {"total":12,"pending":1,"approved":10,"rejected":1,"cancelled":0}
        revenue = conn.execute(LOCATION_REVENUE, PERIOD).mappings().all()
        assert sum(row["payment_count"] for row in revenue) == 4
        assert sum(row["revenue"] for row in revenue) == 10800
        assert sum(row.completed_rentals for row in conn.execute(LOYAL_CLIENTS, PERIOD)) == 2
        assert len(conn.execute(AVAILABLE_CARS, PERIOD).all()) == 6
        assert len(conn.execute(RENTALS, PERIOD).all()) == 10
        assert sorted(row.payment_status for row in conn.execute(UNPAID_RENTALS, PERIOD)) == [
            "failed", "pending", "pending",
        ]
        monthly = conn.execute(MONTHLY_REVENUE, PERIOD).one()
        assert monthly.revenue == monthly.change == monthly.cumulative_revenue == 10800
        ranking = conn.execute(CAR_RANKING, PERIOD).all()
        assert sum(row.rental_count for row in ranking) == 3
        assert sum(row.revenue for row in ranking) == 10800
        assert conn.scalar(text("""
            SELECT public.rental_cost(3000, '2025-01-15T12:00:00+03:00', '2025-01-17T09:00:00Z')
        """)) == 6000
        assert conn.scalar(text("""
            SELECT public.rental_cost(3000, '2025-01-15T12:00:00+03:00', '2025-01-17T10:00:00Z')
        """)) == 9000
        location_id = uuid4()
        conn.execute(text("INSERT INTO locations VALUES (:id,'Проверка','Учебный адрес')"), {"id":location_id})
        conn.execute(text("UPDATE locations SET name='CRUD' WHERE id=:id"), {"id":location_id})
        assert conn.scalar(text("SELECT name FROM locations WHERE id=:id"), {"id":location_id}) == "CRUD"
        conn.execute(text("DELETE FROM locations WHERE id=:id"), {"id":location_id})
        params = {"num":"LAB-2"}
        rental = conn.execute(text("SELECT id, total_cost FROM rentals WHERE contract_number=:num"), params).one()
        rejected(conn, "UPDATE rentals SET status='completed' WHERE id=:id", {"id":rental.id})
        for number, constraint in ((2, "uq_payments_rental_pending"), (4, "uq_payments_rental_confirmed")):
            rejected(conn, """
                INSERT INTO payments (id, rental_id, amount, payment_method, status,
                    external_transaction_id, created_at, confirmed_at)
                SELECT :id, p.rental_id, p.amount, p.payment_method, p.status,
                       CASE WHEN p.status='confirmed' THEN :external END, p.created_at, p.confirmed_at
                FROM payments p JOIN rentals r ON r.id=p.rental_id WHERE r.contract_number=:contract
            """, {"id": uuid4(), "external": f"lab-copy-{number}", "contract": f"LAB-{number}"},
                constraint=constraint)
        try:
            with conn.begin_nested():
                conn.execute(text("UPDATE rentals SET status='confirmed' WHERE id=:id"), {"id":rental.id})
                conn.execute(text("""
                    UPDATE payments SET status='confirmed', external_transaction_id='lab-wrong',
                        confirmed_at=now(), amount=amount+1 WHERE rental_id=:id
                """), {"id":rental.id})
        except IntegrityError:
            pass
        else:
            raise AssertionError("Частичные изменения не откатились")
        assert conn.scalar(text("SELECT status FROM rentals WHERE id=:id"), {"id":rental.id}) == "reserved"
        assert conn.scalar(text("SELECT status FROM payments WHERE rental_id=:id"), {"id":rental.id}) == "pending"
        conn.execute(text("UPDATE rentals SET status='confirmed' WHERE id=:id"), {"id":rental.id})
        conn.execute(text("""
            UPDATE payments SET status='confirmed', external_transaction_id='lab-valid', confirmed_at=now()
            WHERE rental_id=:id
        """), {"id":rental.id})
        assert conn.scalar(text("""
            SELECT count(*) FROM payments p JOIN rentals r ON r.id=p.rental_id
            WHERE r.id=:id AND p.status='confirmed' AND r.status='confirmed'
        """), {"id":rental.id}) == 1
        assert conn.scalar(text("""
            SELECT count(*) FROM audit_log WHERE record_id=:id
            AND table_name='rentals' AND new_data->>'status'='confirmed'
        """), {"id":rental.id}) == 1
        transaction.rollback()
    verify_payment_service(engine)
    print("Контрольные отчёты, CRUD, ограничения, успешная операция, аудит и откат проверены.")


def verify_payment_service(engine):
    with engine.connect() as conn:
        lab_connection(conn)
        pending, paid = conn.execute(text("""
            SELECT r.id AS rental_id, c.id AS client_id, c.user_id, p.id AS payment_id
            FROM rentals r JOIN clients c ON c.id=r.client_id JOIN payments p ON p.rental_id=r.id
            WHERE r.contract_number IN ('LAB-2', 'LAB-4') ORDER BY r.contract_number
        """)).all()

    def context(row):
        return CurrentUserContext(
            user=User(row.user_id, "lab", "!", UserStatus.ACTIVE),
            session_id=uuid4(), expires_at=datetime.now(UTC) + timedelta(hours=1),
            roles=("client",), client_id=row.client_id,
        )

    provider = Mock(spec=PaymentProviderABC)
    service = PaymentService(SqlAlchemyUnitOfWork(sessionmaker(bind=engine)), provider)
    current = context(pending)
    payment, created = service.create(current, pending.rental_id, PaymentMethod.CARD)
    assert not created and payment.id == pending.payment_id and payment.status is PaymentStatus.PENDING
    for action, error in (
        (lambda: service.create(context(paid), paid.rental_id, PaymentMethod.CARD), PaymentAlreadyConfirmed),
        (lambda: service.reconcile(current, pending.rental_id, paid.payment_id), PaymentNotFound),
        (lambda: service.history(current, paid.rental_id), RentalNotFound),
    ):
        try:
            action()
        except error:
            continue
        raise AssertionError(f"Прикладной сервис не вернул {error.__name__}")
    assert not provider.mock_calls
    print("Сервис оплаты проверен: повтор pending, оплаченный и чужой договор, платёж другого договора.")


def explain(engine, repetitions, plans_path):
    if repetitions < 1:
        raise ValueError("Нужно хотя бы одно измерение")
    with engine.connect() as conn, conn.begin() as transaction:
        lab_connection(conn)
        request_count = conn.scalar(text("SELECT count(*) FROM rental_requests"))
        if request_count < 100_000:
            raise ValueError("Для EXPLAIN нужен набор от 100 000 заявок")
        for table in ("cars", "rentals", "payments"):
            conn.execute(text(f"ANALYZE {table}"))
        params = dict(PERIOD)
        params["location_id"] = conn.scalar(text("SELECT id FROM locations ORDER BY name LIMIT 1"))
        params["client_id"] = conn.scalar(text("SELECT id FROM clients ORDER BY id LIMIT 1"))
        results = {
            "postgresql": conn.scalar(text("SHOW server_version")),
            "request_count": request_count,
            "repetitions": repetitions,
            "queries": [],
        }
        print("| Запрос | Фаза | Доступ к таблицам | Медиана, мс | Shared Hit / Read |")
        print("|---|---|---|---:|---|")
        cases = (
            ("Свободные машины", AVAILABLE_CARS, """
                CREATE INDEX lab_available_location_id ON cars (current_location_id, id)
                WHERE status = 'available'
            """),
            ("Договоры клиента", RENTALS, """
                CREATE INDEX lab_rentals_client_start ON rentals (client_id, start_date DESC, id DESC)
            """),
            ("Выручка за период", LOCATION_REVENUE, """
                CREATE INDEX lab_paid_time ON payments (confirmed_at) INCLUDE (rental_id, amount)
                WHERE status = 'confirmed'
            """),
        )
        for name, query, index in cases:
            comparison = {
                "name": name, "sql": str(query).strip(), "index": index.strip(),
                "parameters": {key: params[key] for key in query.compile().params},
                "phases": {},
            }
            results["queries"].append(comparison)
            with conn.begin_nested() as trial:
                if query is LOCATION_REVENUE:
                    conn.execute(text("DROP INDEX IF EXISTS public.ix_payments_confirmed_at"))
                for phase_key, phase in (("before", "До"), ("after", "После")):
                    if phase_key == "after":
                        conn.execute(text(index))
                    statement = text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + str(query))
                    conn.execute(statement, params).scalar_one()
                    samples = [conn.execute(statement, params).scalar_one()[0] for _ in range(repetitions)]
                    representative = sorted(samples, key=lambda row: row["Execution Time"])[len(samples)//2]
                    plan = representative["Plan"]
                    times = median(row["Execution Time"] for row in samples)
                    comparison["phases"][phase_key] = {
                        "median_execution_ms": times,
                        "execution_samples_ms": [row["Execution Time"] for row in samples],
                        "explain": representative,
                    }
                    scans = ", ".join(sorted(set(scan_types(plan))))
                    print(f"| {name} | {phase} | {scans} | {times:.3f} | "
                          f"{plan.get('Shared Hit Blocks', 0)} / {plan.get('Shared Read Blocks', 0)} |")
                trial.rollback()
        transaction.rollback()
    plans_path.write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"Полные планы сохранены в {plans_path}")


def scan_types(plan):
    if "Scan" in plan["Node Type"]:
        yield plan["Node Type"]
    for child in plan.get("Plans", []):
        yield from scan_types(child)


def race(engine):
    starts = datetime(2040, 1, 1, tzinfo=UTC)
    common = {"car": uuid4(), "starts": starts, "ends": starts+timedelta(days=1)}
    rentals = [uuid4(), uuid4()]
    with engine.begin() as conn:
        lab_connection(conn)
        source = conn.execute(text("""
            SELECT id AS client, user_id AS actor, (SELECT id FROM locations LIMIT 1) AS location
            FROM clients LIMIT 1
        """)).mappings().one()
        common.update(source)
        conn.execute(text("""
            INSERT INTO cars (id,vin,brand,model,license_plate,daily_rate,status,current_location_id)
            VALUES (:car,:vin,'Учебный','Гонка',:plate,1000,'available',:location)
        """), {**common, "vin":common["car"].hex[:17].upper(), "plate":common["car"].hex[:20].upper()})
        for rental in rentals:
            params = {**common, "request": uuid4(), "rental": rental, "contract": f"LABR-{rental.hex}"}
            conn.execute(text("""
                INSERT INTO rental_requests (
                    id,client_id,car_id,pickup_location_id,return_location_id,requested_start_at,requested_end_at,status
                ) VALUES (:request,:client,:car,:location,:location,:starts,:ends,'approved')
            """), params)
            conn.execute(text("""
                INSERT INTO rentals (id,request_id,client_id,car_id,pickup_location_id,return_location_id,
                    contract_number,start_date,end_date,daily_rate_at_booking,total_cost,status)
                VALUES (:rental,:request,:client,:car,:location,:location,:contract,:starts,:ends,1000,1000,'draft')
            """), params)

    second_read = Event()
    check = text("SELECT public.car_has_booking(:car,:starts,:ends,NULL)")
    lock = text("SELECT id FROM cars WHERE id=:car FOR UPDATE")
    transition = text("UPDATE rentals SET status=:status WHERE id=:rental")

    def contender():
        with engine.begin() as conn:
            lab_connection(conn)
            conn.execute(text("SET LOCAL lock_timeout='10s'"))
            assert conn.scalar(check, common) is False
            second_read.set()
            conn.execute(lock, common)
            assert conn.scalar(check, common) is True
            conn.execute(text("SELECT set_config('app.actor_user_id', :actor, true)"),
                         {"actor":str(common["actor"])})
            conn.execute(text("SET LOCAL app.rental_cancellation_reason='Конфликт учебного резерва'"))
            conn.execute(transition, {"rental":rentals[1],"status":"cancelled"})
        return "RESERVATION_CONFLICT"

    with ThreadPoolExecutor(max_workers=1) as pool:
        with engine.begin() as conn:
            lab_connection(conn)
            assert conn.scalar(check, common) is False
            conn.execute(lock, common)
            task = pool.submit(contender)
            assert second_read.wait(8), "Второе подключение не выполнило исходное чтение"
            assert conn.scalar(check, common) is False
            conn.execute(text("SELECT set_config('app.actor_user_id', :actor, true)"),
                         {"actor":str(common["actor"])})
            conn.execute(text("UPDATE rentals SET status='reserved', signed_at=clock_timestamp() WHERE id=:id"),
                         {"id":rentals[0]})
        assert task.result() == "RESERVATION_CONFLICT"
    with engine.connect() as conn:
        statuses = conn.execute(text("SELECT status FROM rentals WHERE car_id=:car ORDER BY status"),
                                common).scalars().all()
        assert statuses == ["cancelled", "reserved"]
    print("Оба подключения сначала видели свободное авто. После блокировки один резерв создан, второй отменён.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    seed = sub.add_parser("seed")
    for flag, default in (("seed", 42), ("rentals", 1000), ("cars", 200), ("clients", 100), ("batch", 5000)):
        seed.add_argument(f"--{flag}", default=default, type=int)
    sub.add_parser("verify")
    sub.add_parser("race")
    explain_parser = sub.add_parser("explain")
    explain_parser.add_argument("--repetitions", default=3, type=int)
    explain_parser.add_argument("--plans", type=Path, default=Path("docs/explain-plans.json"))
    args = parser.parse_args()
    url = os.environ.get("DATABASE_LAB_URL")
    if not url:
        parser.error("Задайте DATABASE_LAB_URL для отдельной PostgreSQL БД")
    engine = create_engine(url, isolation_level="READ COMMITTED", hide_parameters=True, connect_args={"options":"-c timezone=UTC"})
    try:
        if args.command == "seed":
            seed_database(engine, args)
        elif args.command == "verify":
            verify(engine)
        elif args.command == "race":
            race(engine)
        else:
            explain(engine, args.repetitions, args.plans)
    except SQLAlchemyError as exc:
        parser.exit(1, f"Операция БД отменена ({type(exc).__name__})\n")
    except (ValueError, AssertionError, OSError) as exc:
        parser.exit(1, f"Проверка не пройдена: {exc}\n")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
