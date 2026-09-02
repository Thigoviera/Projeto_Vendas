from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    email: str = Field(..., description="Email de acesso do usuário")
    nome: str = Field(..., min_length=2, max_length=100, description="Nome completo ou apelido")


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Senha de acesso (mínimo 6 caracteres)")


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(UserBase):
    id: int
    is_active: bool
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenPayload(BaseModel):
    sub: str | None = None
    exp: int | None = None

