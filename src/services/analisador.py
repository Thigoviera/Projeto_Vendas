import json
from pathlib import Path
from typing import Any


def calcular_metricas_oferta(
    preco_atual: float,
    preco_anterior: float,
    avaliacao: float = 0.0,
    quantidade_avaliacoes: int = 0,
    comissao: float = 0.0,
) -> tuple[float, int, str]:
    """Calcula desconto, pontos e classificação transparente para uma oferta.
    
    Retorna: (desconto_pct, pontos, classificacao)
    """
    preco_atual = float(preco_atual)
    preco_anterior = float(preco_anterior)
    if preco_anterior <= 0 or preco_atual <= 0:
        raise ValueError("Os preços devem ser maiores que zero.")

    desconto = max(0.0, ((preco_anterior - preco_atual) / preco_anterior) * 100)
    pontos = 0

    # 1. Desconto (até 40 pontos)
    if desconto >= 40:
        pontos += 40
    elif desconto >= 30:
        pontos += 30
    elif desconto >= 20:
        pontos += 20
    elif desconto >= 10:
        pontos += 10

    # 2. Avaliação média (até 25 pontos)
    avaliacao = float(avaliacao or 0)
    if avaliacao >= 4.8:
        pontos += 25
    elif avaliacao >= 4.5:
        pontos += 20
    elif avaliacao >= 4.0:
        pontos += 10

    # 3. Quantidade de avaliações / Prova social (até 20 pontos)
    quantidade_avaliacoes = int(quantidade_avaliacoes or 0)
    if quantidade_avaliacoes >= 1000:
        pontos += 20
    elif quantidade_avaliacoes >= 500:
        pontos += 15
    elif quantidade_avaliacoes >= 100:
        pontos += 10

    # 4. Comissão de afiliado (até 15 pontos)
    comissao = float(comissao or 0)
    if comissao >= 10:
        pontos += 15
    elif comissao >= 5:
        pontos += 10
    elif comissao >= 2:
        pontos += 5

    classificacao = "PUBLICAR" if pontos >= 75 else "ANALISAR" if pontos >= 50 else "NÃO PUBLICAR"
    return round(desconto, 2), pontos, classificacao


def analisar_oferta(produto: dict[str, Any]) -> dict[str, Any]:
    """Mantido para compatibilidade com o formato de dicionário."""
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=produto["preco_atual"],
        preco_anterior=produto["preco_anterior"],
        avaliacao=produto.get("avaliacao", 0.0),
        quantidade_avaliacoes=produto.get("quantidade_avaliacoes", 0),
        comissao=produto.get("comissao", 0.0),
    )
    return {
        **produto,
        "desconto": desconto,
        "pontos": pontos,
        "classificacao": classificacao,
    }


def carregar_produtos(caminho: Path) -> list[dict[str, Any]]:
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8") as arquivo:
        return json.load(arquivo)


def salvar_produtos(caminho: Path, produtos: list[dict[str, Any]]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8") as arquivo:
        json.dump(produtos, arquivo, ensure_ascii=False, indent=2)


def analisar_produtos(produtos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        (analisar_oferta(produto) for produto in produtos),
        key=lambda oferta: oferta["pontos"],
        reverse=True,
    )

