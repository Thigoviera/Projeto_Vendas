import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.app import app
from src.core.database import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def auth_headers(client):
    # Cria um usuário de teste
    res = client.post(
        "/api/v1/auth/register",
        json={
            "nome": "Usuário Teste",
            "email": "teste@exemplo.com",
            "password": "senha_segura_123",
        },
    )
    data = res.json()
    token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def second_user_auth_headers(client):
    # Cria um segundo usuário para testes de isolamento
    res = client.post(
        "/api/v1/auth/register",
        json={
            "nome": "Segundo Usuário",
            "email": "segundo@exemplo.com",
            "password": "senha_segura_456",
        },
    )
    data = res.json()
    token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}

