"""Consulta de dados públicos pela API oficial do Mercado Livre.

Esta integração recebe apenas links de páginas de produto do Mercado Livre ou
links encurtados meli.la. Ela não faz login, não acessa dados da conta do
afiliado e não tenta descobrir comissões.
"""

import json
import re
from os import getenv
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen


DOMINIOS_PERMITIDOS = {"meli.la", "www.mercadolivre.com.br", "mercadolivre.com.br"}
PADRAO_ITEM = re.compile(r"MLB[-_]?([0-9]{6,})", re.IGNORECASE)


def _obter_url_final(link: str) -> str:
    dominio = urlparse(link).netloc.lower().split(":")[0]
    if dominio not in DOMINIOS_PERMITIDOS:
        raise ValueError("Use um link de produto do Mercado Livre ou um link meli.la.")
    try:
        requisicao = Request(link, headers={"User-Agent": "OfertasInteligentes/0.1"})
        with urlopen(requisicao, timeout=12) as resposta:  # noqa: S310 - domínio validado acima
            return resposta.geturl()
    except (HTTPError, URLError) as erro:
        raise ValueError("Não foi possível abrir este link. Tente novamente mais tarde.") from erro


def extrair_item_id(link: str) -> str:
    """Obtém o identificador MLB de um link direto, sem ler o conteúdo da página."""
    url_final = unquote(_obter_url_final(link))
    encontrados = PADRAO_ITEM.findall(url_final)
    if not encontrados:
        raise ValueError("Este link não aponta para um produto específico. Abra o produto e use Compartilhar.")
    # O id da publicação costuma ser o identificador mais longo quando o link
    # contém também o id do catálogo (p/MLB...).
    return "MLB" + max(encontrados, key=len)


def _consultar_api(caminho: str) -> dict:
    cabecalhos = {"Accept": "application/json", "User-Agent": "OfertasInteligentes/0.1"}
    token = getenv("MELI_ACCESS_TOKEN")
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    try:
        requisicao = Request(f"https://api.mercadolibre.com{caminho}", headers=cabecalhos)
        with urlopen(requisicao, timeout=12) as resposta:  # API oficial do Mercado Livre
            return json.loads(resposta.read().decode("utf-8"))
    except (HTTPError, URLError, json.JSONDecodeError) as erro:
        raise ValueError("A API do Mercado Livre não retornou dados para este produto.") from erro


def importar_produto(link_afiliado: str) -> dict:
    item_id = extrair_item_id(link_afiliado)
    item = _consultar_api(f"/items/{item_id}")
    try:
        avaliacoes = _consultar_api(f"/reviews/item/{item_id}")
    except ValueError:
        avaliacoes = {}

    preco_atual = float(item["price"])
    preco_anterior = float(item.get("original_price") or preco_atual)
    quantidade_avaliacoes = int(avaliacoes.get("paging", {}).get("total", 0))
    return {
        "produto": item["title"],
        "preco_atual": preco_atual,
        "preco_anterior": preco_anterior,
        "avaliacao": float(avaliacoes.get("rating_average") or 0),
        "quantidade_avaliacoes": quantidade_avaliacoes,
        "comissao": 0,
        "fonte": "Mercado Livre",
        "item_id": item_id,
        "url_afiliado": link_afiliado,
    }
