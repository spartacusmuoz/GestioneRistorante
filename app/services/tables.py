from sqlalchemy.orm import Session

from app.models.table import DiningTable


def list_tables(db: Session) -> list[DiningTable]:
    return db.query(DiningTable).order_by(DiningTable.number).all()


def create_table(db: Session, *, number: int, capacity: int) -> DiningTable:
    t = DiningTable(number=number, capacity=capacity)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t
