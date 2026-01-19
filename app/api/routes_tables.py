from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_role
from app.schemas.tables import TableCreate, TableOut
from app.services.tables import create_table, list_tables

router = APIRouter(prefix="/tables", tags=["tables"])


@router.get("/", response_model=list[TableOut])
def get_tables(db: Session = Depends(get_db)):
    return list_tables(db)


@router.post("/", response_model=TableOut, dependencies=[Depends(require_role("staff"))])
def add_table(payload: TableCreate, db: Session = Depends(get_db)):
    return create_table(db, number=payload.number, capacity=payload.capacity)
