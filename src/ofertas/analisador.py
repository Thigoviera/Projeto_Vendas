import json
from pathlib import Path
from typing import Any


def analisar_oferta(produto: dict[str, Any]) -> dict[str, Any]:
    """Calcula uma pontuação transparente para uma oferta cadastrada manualmente."""
    preco_atual = float(produto["preco_atual"])
    preco_anterior = float(produto["preco_anterior"])
    if preco_anterior <= 0 or preco_atual <= 0:
        raise ValueError("Os preços devem ser maiores que zero.")

    desconto = max(0, ((preco_anterior - preco_atual) / preco_anterior) * 100)
    pontos = 0

    if desconto >= 40:
        pontos += 40
    elif desconto >= 30:
        pontos += 30
    elif desconto >= 20:
        pontos += 20
    elif desconto >= 10:
        pontos += 10

    avaliacao = float(produto.get("avaliacao", 0))
    if avaliacao >= 4.8:
        pontos += 25
    elif avaliacao >= 4.5:
        pontos += 20
    elif avaliacao >= 4.0:
        pontos += 10

    quantidade_avaliacoes = int(produto.get("quantidade_avaliacoes", 0))
    if quantidade_avaliacoes >= 1000:
        pontos += 20
    elif quantidade_avaliacoes >= 500:
        pontos += 15
    elif quantidade_avaliacoes >= 100:
        pontos += 10

    comissao = float(produto.get("comissao", 0))
    if comissao >= 10:
        pontos += 15
    elif comissao >= 5:
        pontos += 10
    elif comissao >= 2:
        pontos += 5

    classificacao = "PUBLICAR" if pontos >= 75 else "ANALISAR" if pontos >= 50 else "NÃO PUBLICAR"
    return {
        **produto,
        "desconto": desconto,
        "pontos": pontos,
        "classificacao": classificacao,
    }


def carregar_produtos(caminho: Path) -> list[dict[str, Any]]:
    with caminho.open(encoding="utf-8") as arquivo:
        return json.load(arquivo)


def salvar_produtos(caminho: Path, produtos: list[dict[str, Any]]) -> None:
    """Salva o cadastro local de forma legível para a primeira versão do projeto."""
    with caminho.open("w", encoding="utf-8") as arquivo:
        json.dump(produtos, arquivo, ensure_ascii=False, indent=2)


def analisar_produtos(produtos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted((analisar_oferta(produto) for produto in produtos), key=lambda oferta: oferta["pontos"], reverse=True)
