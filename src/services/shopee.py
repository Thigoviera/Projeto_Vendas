"""Integração com a API GraphQL oficial do programa de afiliados da Shopee Brasil.

Requer SHOPEE_APP_ID e SHOPEE_APP_SECRET aprovados em https://affiliate.shopee.com.br.
A assinatura segue o padrão da documentação: SHA256(AppId + Timestamp + Payload + Secret).
"""

import hashlib
import json
import time

from src.core.config import settings
from src.services import http
from src.services.http import ErroIntegracao

CONSULTA_OFERTAS = """
query ($keyword: String, $limit: Int, $page: Int, $sortType: Int) {
  productOfferV2(keyword: $keyword, limit: $limit, page: $page, sortType: $sortType) {
    nodes {
      itemId
      productName
      priceMin
      priceMax
      priceDiscountRate
      ratingStar
      sales
      commissionRate
      imageUrl
      offerLink
      productLink
      shopName
    }
  }
}
""".strip()


def configurada() -> bool:
    return bool(settings.SHOPEE_APP_ID and settings.SHOPEE_APP_SECRET)


def assinar(app_id: str, segredo: str, timestamp: int, payload: str) -> str:
    return hashlib.sha256(f"{app_id}{timestamp}{payload}{segredo}".encode("utf-8")).hexdigest()


TENTATIVAS = 3
PAUSA_SEGUNDOS = 2.0
_ultima_chamada = 0.0


def _graphql(consulta: str, variaveis: dict) -> dict:
    """Chama a API com pausa entre chamadas e novas tentativas.

    A Shopee às vezes devolve "error [10000]: System Error" em chamadas seguidas;
    esperar e tentar de novo pode resolver.
    """
    global _ultima_chamada
    ultimo_erro: Exception | None = None
    for tentativa in range(TENTATIVAS):
        espera = PAUSA_SEGUNDOS * (tentativa + 1) - (time.time() - _ultima_chamada)
        if espera > 0:
            time.sleep(espera)
        try:
            return _graphql_uma_vez(consulta, variaveis)
        except ValueError as erro:
            ultimo_erro = erro
            if "10000" not in str(erro) and "falhou" not in str(erro):
                raise
        finally:
            _ultima_chamada = time.time()
    raise ultimo_erro


def _graphql_uma_vez(consulta: str, variaveis: dict) -> dict:
    if not configurada():
        raise ValueError("Shopee não configurada: preencha SHOPEE_APP_ID e SHOPEE_APP_SECRET no .env.")
    payload = json.dumps({"query": consulta, "variables": variaveis}, separators=(",", ":"))
    timestamp = int(time.time())
    assinatura = assinar(settings.SHOPEE_APP_ID, settings.SHOPEE_APP_SECRET, timestamp, payload)
    cabecalhos = {
        "Content-Type": "application/json",
        "Authorization": (
            f"SHA256 Credential={settings.SHOPEE_APP_ID}, "
            f"Timestamp={timestamp}, Signature={assinatura}"
        ),
    }
    try:
        resposta = http.requisitar_json(
            "POST", settings.SHOPEE_API_URL, cabecalhos, corpo_bruto=payload.encode("utf-8")
        )
    except ErroIntegracao as erro:
        raise ValueError(f"API da Shopee falhou: {erro}") from erro
    if resposta.get("errors"):
        raise ValueError(f"API da Shopee recusou a consulta: {resposta['errors'][0].get('message')}")
    return resposta.get("data") or {}


def _converter(no: dict) -> dict | None:
    preco_atual = float(no.get("priceMin") or 0)
    if preco_atual <= 0 or not no.get("offerLink"):
        return None
    taxa_desconto = float(no.get("priceDiscountRate") or 0)
    preco_anterior = preco_atual / (1 - taxa_desconto / 100) if 0 < taxa_desconto < 100 else preco_atual
    return {
        "produto": no.get("productName", "Produto sem título"),
        "preco_atual": round(preco_atual, 2),
        "preco_anterior": round(preco_anterior, 2),
        "avaliacao": float(no.get("ratingStar") or 0),
        # A Shopee não expõe número de avaliações; usamos vendas como prova social.
        "quantidade_avaliacoes": int(no.get("sales") or 0),
        "comissao": round(float(no.get("commissionRate") or 0) * 100, 2),
        "fonte": "Shopee",
        "item_id": f"SHP{no.get('itemId')}",
        "url_afiliado": no["offerLink"],
        "imagem_url": no.get("imageUrl"),
    }


def buscar_ofertas(palavra_chave: str, limite: int = 20) -> list[dict]:
    dados = _graphql(
        CONSULTA_OFERTAS,
        {"keyword": palavra_chave, "limit": min(max(limite, 1), 50), "page": 1, "sortType": 2},
    )
    nos = (dados.get("productOfferV2") or {}).get("nodes") or []
    return [oferta for oferta in (_converter(no) for no in nos) if oferta]
