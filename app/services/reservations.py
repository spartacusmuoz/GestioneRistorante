from datetime import datetime, timedelta, timezone


from sqlalchemy.orm import Session

from app.models.reservation import Reservation
from app.models.table import DiningTable

ACTIVE_STATUSES = {"pending", "confirmed", "completed"}

def _naive_utc(dt: datetime) -> datetime:
    # aware -> UTC naive
    if dt.tzinfo is not None and dt.utcoffset() is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    # già naive
    return dt

def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    a_start = _naive_utc(a_start)
    a_end   = _naive_utc(a_end)
    b_start = _naive_utc(b_start)
    b_end   = _naive_utc(b_end)
    return a_start < b_end and b_start < a_end



def is_table_available(
    db: Session,
    *,
    table_id: int,
    start_time: datetime,
    duration_minutes: int,
    exclude_reservation_id: int | None = None,
) -> bool:
    end_time = start_time + timedelta(minutes=duration_minutes)

    q = db.query(Reservation).filter(Reservation.table_id == table_id)
    q = q.filter(Reservation.status.in_(list(ACTIVE_STATUSES)))
    if exclude_reservation_id is not None:
        q = q.filter(Reservation.id != exclude_reservation_id)

    existing = q.all()
    for r in existing:
        r_end = r.start_time + timedelta(minutes=r.duration_minutes)
        if _overlaps(start_time, end_time, r.start_time, r_end):
            return False
    return True


def suggest_available_tables(
    db: Session,
    *,
    start_time: datetime,
    duration_minutes: int,
    guests: int,
) -> list[DiningTable]:
    tables = db.query(DiningTable).filter(DiningTable.capacity >= guests).order_by(DiningTable.capacity).all()
    avail: list[DiningTable] = []
    for t in tables:
        if is_table_available(db, table_id=t.id, start_time=start_time, duration_minutes=duration_minutes):
            avail.append(t)
    return avail


def create_reservation(
    db: Session,
    *,
    table_id: int,
    customer_id: int,
    start_time: datetime,
    duration_minutes: int,
    guests: int,
) -> Reservation:
    if not is_table_available(db, table_id=table_id, start_time=start_time, duration_minutes=duration_minutes):
        raise ValueError("Table not available")

    r = Reservation(
        table_id=table_id,
        customer_id=customer_id,
        start_time=start_time,
        duration_minutes=duration_minutes,
        guests=guests,
        status="pending",
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


def update_reservation(db: Session, reservation: Reservation) -> Reservation:
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation
