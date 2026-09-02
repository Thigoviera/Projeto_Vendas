def test_register_usuario_sucesso(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "nome": "Carlos Silva",
            "email": "carlos@exemplo.com",
            "password": "senha_forte_123",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "carlos@exemplo.com"
    assert data["user"]["nome"] == "Carlos Silva"


def test_register_email_duplicado(client):
    payload = {
        "nome": "Mariana",
        "email": "mariana@exemplo.com",
        "password": "senha_forte_123",
    }
    res1 = client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == 201

    res2 = client.post("/api/v1/auth/register", json=payload)
    assert res2.status_code == 400
    assert "Já existe uma conta" in res2.json()["detail"]


def test_login_sucesso(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "nome": "Fernanda",
            "email": "fernanda@exemplo.com",
            "password": "minhasenha123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "fernanda@exemplo.com", "password": "minhasenha123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "fernanda@exemplo.com"


def test_login_senha_incorreta(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "nome": "Fernanda",
            "email": "fernanda@exemplo.com",
            "password": "minhasenha123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "fernanda@exemplo.com", "password": "senha_errada"},
    )
    assert response.status_code == 401
    assert "incorretos" in response.json()["detail"]


def test_get_me_autenticado(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "teste@exemplo.com"
    assert data["nome"] == "Usuário Teste"


def test_get_me_sem_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401

