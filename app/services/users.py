from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, *, email: str, full_name: str, phone: str | None, role: str, password: str) -> User:
    user = User(
        email=email,
        full_name=full_name,
        phone=phone,
        role=role,
        hashed_password=get_password_hash(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
