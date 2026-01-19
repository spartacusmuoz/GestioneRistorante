import random
from datetime import datetime, timedelta, time

from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.reservation import Reservation
from app.models.table import DiningTable
from app.models.user import User

random.seed(42)


def ensure_schema():
    Base.metadata.create_all(bind=engine)


def seed_tables(db: Session):
    if db.query(DiningTable).count() > 0:
        return
    # 12 tavoli: 2,2,2,2,4,4,4,4,6,6,8,8
    capacities = [2, 2, 2, 2, 4, 4, 4, 4, 6, 6, 8, 8]
    for i, cap in enumerate(capacities, start=1):
        db.add(DiningTable(number=i, capacity=cap))
    db.commit()


def seed_users(db: Session):
    if db.query(User).count() > 0:
        return

    staff = User(
        email="staff@demo.local",
        full_name="Staff Demo",
        phone="+39 000 000 000",
        role="staff",
        hashed_password=get_password_hash("staff123"),
    )
    db.add(staff)

    # 60 clienti demo
    for i in range(1, 61):
        db.add(
            User(
                email=f"customer{i}@demo.local",
                full_name=f"Customer {i}",
                phone=None,
                role="customer",
                hashed_password=get_password_hash("customer123"),
            )
        )
    db.commit()


def _random_time_slot():
    # Fasce tipiche: 12:00-14:00 e 19:00-22:00
    if random.random() < 0.45:
        h = random.choice([12, 12, 13, 13, 14])
    else:
        h = random.choice([19, 19, 20, 20, 21, 22])
    m = random.choice([0, 0, 30])
    return time(h, m)


def seed_reservations(db: Session, days: int = 90):
    if db.query(Reservation).count() > 0:
        return

    tables = db.query(DiningTable).all()
    customers = db.query(User).filter(User.role == "customer").all()

    today = datetime.now().date()
    start_day = today - timedelta(days=days)

    for d in (start_day + timedelta(days=i) for i in range(days)):
        # meno prenotazioni lun-mar, picchi ven-sab
        weekday = d.weekday()  # 0=Mon
        base = {0: 6, 1: 7, 2: 9, 3: 10, 4: 14, 5: 16, 6: 12}[weekday]
        n = max(0, int(random.gauss(mu=base, sigma=2.5)))

        for _ in range(n):
            slot = _random_time_slot()
            start_time = datetime.combine(d, slot)
            duration = random.choice([60, 90, 90, 120])
            guests = random.choice([2, 2, 2, 3, 4, 4, 5, 6])

            # trova tavolo capiente + libero (attempts)
            candidate_tables = sorted([t for t in tables if t.capacity >= guests], key=lambda t: t.capacity)
            random.shuffle(candidate_tables)

            chosen = None
            for t in candidate_tables[:8]:
                # overlap check: naive but ok for seeding
                end_time = start_time + timedelta(minutes=duration)
                conflict = (
                    db.query(Reservation)
                    .filter(Reservation.table_id == t.id)
                    .filter(Reservation.status != "cancelled")
                    .all()
                )
                ok = True
                for r in conflict:
                    r_end = r.start_time + timedelta(minutes=r.duration_minutes)
                    if start_time < r_end and r.start_time < end_time:
                        ok = False
                        break
                if ok:
                    chosen = t
                    break

            if not chosen:
                continue

            customer = random.choice(customers)
            status = random.choices(
                ["confirmed", "pending", "completed", "cancelled"],
                weights=[0.55, 0.15, 0.25, 0.05],
                k=1,
            )[0]

            db.add(
                Reservation(
                    table_id=chosen.id,
                    customer_id=customer.id,
                    start_time=start_time,
                    duration_minutes=duration,
                    guests=guests,
                    status=status,
                )
            )

    db.commit()


def main():
    ensure_schema()
    db = SessionLocal()
    try:
        seed_tables(db)
        seed_users(db)
        seed_reservations(db, days=90)
    finally:
        db.close()

    print("Seed completed. Demo users: staff@demo.local / staff123, customer1@demo.local / customer123")


if __name__ == "__main__":
    main()
