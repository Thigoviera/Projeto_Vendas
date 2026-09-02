import pytest
from src.services.analisador import calcular_metricas_oferta, analisar_oferta


def test_oferta_publicar_nota_maxima():
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=50.0,
        preco_anterior=100.0,  # 50% desconto -> 40 pts
        avaliacao=4.9,         # >= 4.8 -> 25 pts
        quantidade_avaliacoes=1200,  # >= 1000 -> 20 pts
        comissao=12.0,         # >= 10 -> 15 pts
    )
    assert desconto == 50.0
    assert pontos == 100
    assert classificacao == "PUBLICAR"


def test_oferta_analisar_intermediaria():
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=80.0,
        preco_anterior=100.0,  # 20% desconto -> 20 pts
        avaliacao=4.5,         # >= 4.5 -> 20 pts
        quantidade_avaliacoes=200,  # >= 100 -> 10 pts
        comissao=5.0,          # >= 5 -> 10 pts
    )
    assert desconto == 20.0
    assert pontos == 60
    assert classificacao == "ANALISAR"


def test_oferta_nao_publicar():
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=95.0,
        preco_anterior=100.0,  # 5% desconto -> 0 pts
        avaliacao=3.8,         # < 4.0 -> 0 pts
        quantidade_avaliacoes=50,  # < 100 -> 0 pts
        comissao=1.0,          # < 2 -> 0 pts
    )
    assert desconto == 5.0
    assert pontos == 0
    assert classificacao == "NÃO PUBLICAR"


def test_preco_invalido_dispara_erro():
    with pytest.raises(ValueError, match="Os preços devem ser maiores que zero"):
        calcular_metricas_oferta(preco_atual=0.0, preco_anterior=100.0)

    with pytest.raises(ValueError, match="Os preços devem ser maiores que zero"):
        calcular_metricas_oferta(preco_atual=50.0, preco_anterior=-10.0)


def test_analisar_oferta_compatibilidade_dict():
    produto = {
        "produto": "Mouse Gamer",
        "preco_atual": 150.0,
        "preco_anterior": 300.0,
        "avaliacao": 4.8,
        "quantidade_avaliacoes": 1000,
        "comissao": 10.0,
    }
    resultado = analisar_oferta(produto)
    assert resultado["desconto"] == 50.0
    assert resultado["pontos"] == 100
    assert resultado["classificacao"] == "PUBLICAR"
    assert resultado["produto"] == "Mouse Gamer"
