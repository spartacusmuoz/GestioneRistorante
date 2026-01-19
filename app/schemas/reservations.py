from datetime import datetime

from pydantic import BaseModel, Field


class ReservationBase(BaseModel):
    table_id: int
    start_time: datetime
    duration_minutes: int = Field(default=90, ge=30, le=240)
    guests: int = Field(ge=1)


class ReservationCreate(ReservationBase):
    pass


class ReservationUpdate(BaseModel):
    start_time: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=30, le=240)
    guests: int | None = Field(default=None, ge=1)
    status: str | None = Field(default=None, pattern="^(confirmed|pending|completed|cancelled)$")


class ReservationOut(ReservationBase):
    id: int
    customer_id: int
    status: str

    class Config:
        from_attributes = True
