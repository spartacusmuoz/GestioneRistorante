from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_role
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservations import ReservationCreate, ReservationOut, ReservationUpdate
from app.services.reservations import create_reservation, is_table_available, suggest_available_tables, update_reservation

router = APIRouter(prefix="/reservations", tags=["reservations"])


def _day_bounds(d: date) -> tuple[datetime, datetime]:
    start = datetime.combine(d, time(0, 0, 0))
    end = start + timedelta(days=1)
    return start, end


@router.get("/availability")
def availability(
    start_time: datetime,
    guests: int = Query(ge=1),
    duration_minutes: int = Query(default=90, ge=30, le=240),
    db: Session = Depends(get_db),
):
    tables = suggest_available_tables(db, start_time=start_time, duration_minutes=duration_minutes, guests=guests)
    return {"start_time": start_time, "duration_minutes": duration_minutes, "guests": guests, "available_tables": [t.id for t in tables]}


@router.post("/", response_model=ReservationOut)
def create(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {"customer", "staff"}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        r = create_reservation(
            db,
            table_id=payload.table_id,
            customer_id=current_user.id,
            start_time=payload.start_time,
            duration_minutes=payload.duration_minutes,
            guests=payload.guests,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return r


@router.get("/by-date", response_model=list[ReservationOut], dependencies=[Depends(require_role("staff"))])
def by_date(
    d: date,
    db: Session = Depends(get_db),
):
    start, end = _day_bounds(d)
    return (
        db.query(Reservation)
        .filter(Reservation.start_time >= start)
        .filter(Reservation.start_time < end)
        .order_by(Reservation.start_time)
        .all()
    )


@router.get("/my", response_model=list[ReservationOut])
def my_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Reservation)
        .filter(Reservation.customer_id == current_user.id)
        .order_by(Reservation.start_time.desc())
        .all()
    )


@router.patch("/{reservation_id}", response_model=ReservationOut)
def patch_reservation(
    reservation_id: int,
    payload: ReservationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r: Reservation | None = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Reservation not found")

    # ownership rule: customer can update only their own; staff can update any
    if current_user.role == "customer" and r.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    if payload.start_time is not None:
        r.start_time = payload.start_time
    if payload.duration_minutes is not None:
        r.duration_minutes = payload.duration_minutes
    if payload.guests is not None:
        r.guests = payload.guests
    if payload.status is not None:
        r.status = payload.status

    # availability check if time changed or duration changed
    if payload.start_time is not None or payload.duration_minutes is not None:
        if not is_table_available(
            db,
            table_id=r.table_id,
            start_time=r.start_time,
            duration_minutes=r.duration_minutes,
            exclude_reservation_id=r.id,
        ):
            raise HTTPException(status_code=409, detail="Table not available for the requested time")

    return update_reservation(db, r)


@router.delete("/{reservation_id}")
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r: Reservation | None = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Reservation not found")
    if current_user.role == "customer" and r.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    r.status = "cancelled"
    update_reservation(db, r)
    return {"ok": True, "reservation_id": r.id, "status": r.status}
