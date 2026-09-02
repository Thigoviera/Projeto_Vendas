from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.deps import get_current_user, get_db
from src.core.security import create_access_token
from src.models.user import User
from src.schemas.user import Token, UserCreate, UserLogin, UserResponse
from src.services.auth_service import authenticate_user, register_user
from src.services.oferta_service import seed_default_offers_if_empty

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Annotated[Session, Depends(get_db)]):
    """Cria uma nova conta de usuário, popula dados de exemplo e gera token de acesso."""
    try:
        user = register_user(db, user_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Popula ofertas de exemplo iniciais para o novo usuário
    seed_default_offers_if_empty(db, user.id)

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=Token)
def login(user_in: UserLogin, db: Annotated[Session, Depends(get_db)]):
    """Autentica o usuário com email e senha e retorna o token de acesso."""
    user = authenticate_user(db, user_in.email, user_in.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Conta inativa.",
        )

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    """Retorna os dados do usuário autenticado atual."""
    return UserResponse.model_validate(current_user)

