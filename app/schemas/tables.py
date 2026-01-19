from pydantic import BaseModel, Field


class TableBase(BaseModel):
    number: int = Field(ge=1)
    capacity: int = Field(ge=1)


class TableCreate(TableBase):
    pass


class TableOut(TableBase):
    id: int

    class Config:
        from_attributes = True
