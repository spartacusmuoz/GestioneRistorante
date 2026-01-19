from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.users import UserCreate, UserOut
from app.services.users import create_user, get_user_by_email

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=UserOut)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    if get_user_by_email(db, email=str(user_in.email)):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = create_user(
        db,
        email=str(user_in.email),
        full_name=user_in.full_name,
        phone=user_in.phone,
        role=user_in.role,
        password=user_in.password,
    )
    return user


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
