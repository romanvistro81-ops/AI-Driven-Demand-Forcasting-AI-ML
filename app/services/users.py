from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User


def get_user_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email.lower())
    return db.execute(stmt).scalars().first()


def user_exists(db: Session, email: str) -> bool:
    return get_user_by_email(db, email) is not None


def create_user(db: Session, email: str, password_hash: str) -> User:
    normalized = email.lower()
    if user_exists(db, normalized):
        raise ValueError("User already exists")

    user = User(email=normalized, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

