from sqlalchemy.orm import Session

from src.core.security import hash_password, verify_password
from src.models.user import User
from src.schemas.user import UserCreate


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.strip().lower()).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def register_user(db: Session, user_in: UserCreate) -> User:
    email_clean = user_in.email.strip().lower()
    if get_user_by_email(db, email_clean):
        raise ValueError("Já existe uma conta cadastrada com este e-mail.")

    user = User(
        email=email_clean,
        nome=user_in.nome.strip(),
        hashed_password=hash_password(user_in.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

