def test_criar_e_listar_ofertas(client, auth_headers):
    # Cria uma oferta
    res = client.post(
        "/api/v1/ofertas/",
        headers=auth_headers,
        json={
            "produto": "Monitor Ultrawide 34",
            "preco_atual": 1500.0,
            "preco_anterior": 3000.0,
            "avaliacao": 4.9,
            "quantidade_avaliacoes": 1500,
            "comissao": 10.0,
            "fonte": "Amazon",
            "url_afiliado": "https://amzn.to/exemplo",
        },
    )
    assert res.status_code == 201
    oferta = res.json()
    assert oferta["produto"] == "Monitor Ultrawide 34"
    assert oferta["desconto"] == 50.0
    assert oferta["pontos"] == 100
    assert oferta["classificacao"] == "PUBLICAR"

    # Lista ofertas
    list_res = client.get("/api/v1/ofertas/", headers=auth_headers)
    assert list_res.status_code == 200
    produtos_nomes = [o["produto"] for o in list_res.json()]
    assert "Monitor Ultrawide 34" in produtos_nomes


def test_filtros_status_e_busca(client, auth_headers):
    # Cria produto com status NÃO PUBLICAR
    client.post(
        "/api/v1/ofertas/",
        headers=auth_headers,
        json={
            "produto": "Cabo USB Barato",
            "preco_atual": 9.90,
            "preco_anterior": 10.0,
            "avaliacao": 3.0,
            "quantidade_avaliacoes": 5,
            "comissao": 0.0,
        },
    )

    # Filtro status=NÃO PUBLICAR
    res_filtro = client.get("/api/v1/ofertas/?status=NÃO PUBLICAR", headers=auth_headers)
    assert res_filtro.status_code == 200
    for item in res_filtro.json():
        assert item["classificacao"] == "NÃO PUBLICAR"

    # Busca por termo
    res_busca = client.get("/api/v1/ofertas/?busca=Cabo", headers=auth_headers)
    assert res_busca.status_code == 200
    assert any("Cabo" in item["produto"] for item in res_busca.json())


def test_salvar_importacoes_em_lote(client, auth_headers):
    payload = {
        "produtos": [
            {
                "produto": "Importado 1",
                "preco_atual": 100.0,
                "preco_anterior": 200.0,
                "avaliacao": 4.8,
                "quantidade_avaliacoes": 600,
                "comissao": 8.0,
                "fonte": "Mercado Livre",
                "item_id": "MLB123456",
            },
            {
                "produto": "Importado 2",
                "preco_atual": 50.0,
                "preco_anterior": 80.0,
                "avaliacao": 4.5,
                "quantidade_avaliacoes": 200,
                "comissao": 5.0,
                "fonte": "Mercado Livre",
                "item_id": "MLB789012",
            },
        ]
    }
    res = client.post("/api/v1/ofertas/salvar-importacoes", headers=auth_headers, json=payload)
    assert res.status_code == 201
    salvas = res.json()
    assert len(salvas) == 2
    assert salvas[0]["item_id"] == "MLB123456"


def test_editar_oferta_recalcula_pontos(client, auth_headers):
    # Cria oferta inicial (com desconto baixo)
    res = client.post(
        "/api/v1/ofertas/",
        headers=auth_headers,
        json={
            "produto": "Smartwatch XYZ",
            "preco_atual": 190.0,
            "preco_anterior": 200.0,  # 5% desconto
            "avaliacao": 3.5,
            "quantidade_avaliacoes": 50,
            "comissao": 1.0,
        },
    )
    oferta_id = res.json()["id"]
    assert res.json()["classificacao"] == "NÃO PUBLICAR"
    assert res.json()["pontos"] == 0

    # Atualiza preço e avaliação para uma super promoção
    update_res = client.put(
        f"/api/v1/ofertas/{oferta_id}",
        headers=auth_headers,
        json={
            "preco_atual": 100.0,  # 50% desconto
            "avaliacao": 4.9,
            "quantidade_avaliacoes": 1200,
            "comissao": 10.0,
        },
    )
    assert update_res.status_code == 200
    atualizada = update_res.json()
    assert atualizada["desconto"] == 50.0
    assert atualizada["pontos"] == 100
    assert atualizada["classificacao"] == "PUBLICAR"


def test_excluir_oferta(client, auth_headers):
    res = client.post(
        "/api/v1/ofertas/",
        headers=auth_headers,
        json={
            "produto": "Item para Deletar",
            "preco_atual": 50.0,
            "preco_anterior": 100.0,
        },
    )
    oferta_id = res.json()["id"]

    del_res = client.delete(f"/api/v1/ofertas/{oferta_id}", headers=auth_headers)
    assert del_res.status_code == 204

    get_res = client.get(f"/api/v1/ofertas/{oferta_id}", headers=auth_headers)
    assert get_res.status_code == 404


def test_isolamento_de_ofertas_entre_usuarios(client, auth_headers, second_user_auth_headers):
    # Usuário 1 cria oferta secreta
    res1 = client.post(
        "/api/v1/ofertas/",
        headers=auth_headers,
        json={
            "produto": "Oferta Secreta Usuario 1",
            "preco_atual": 80.0,
            "preco_anterior": 100.0,
        },
    )
    oferta_id_u1 = res1.json()["id"]

    # Usuário 2 não deve ver a oferta do Usuário 1 na listagem
    list_u2 = client.get("/api/v1/ofertas/", headers=second_user_auth_headers)
    assert list_u2.status_code == 200
    produtos_u2 = [o["produto"] for o in list_u2.json()]
    assert "Oferta Secreta Usuario 1" not in produtos_u2

    # Usuário 2 tenta acessar diretamente o ID da oferta do Usuário 1 -> 404
    get_u2 = client.get(f"/api/v1/ofertas/{oferta_id_u1}", headers=second_user_auth_headers)
    assert get_u2.status_code == 404

    # Usuário 2 tenta editar a oferta do Usuário 1 -> 404
    put_u2 = client.put(
        f"/api/v1/ofertas/{oferta_id_u1}",
        headers=second_user_auth_headers,
        json={"preco_atual": 10.0},
    )
    assert put_u2.status_code == 404

    # Usuário 2 tenta deletar a oferta do Usuário 1 -> 404
    del_u2 = client.delete(f"/api/v1/ofertas/{oferta_id_u1}", headers=second_user_auth_headers)
    assert del_u2.status_code == 404


def test_metricas_usuario(client, auth_headers):
    res = client.get("/api/v1/ofertas/metricas", headers=auth_headers)
    assert res.status_code == 200
    metricas = res.json()
    assert "total_ofertas" in metricas
    assert "prontas_publicar" in metricas
    assert "em_analise" in metricas
    assert "nao_publicar" in metricas
    assert "melhor_desconto" in metricas

