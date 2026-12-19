"""Integração com a API oficial do Mercado Livre: importar link e buscar ofertas."""

import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from src.core.config import settings
from src.services import http
from src.services.http import ErroIntegracao

DOMINIOS_PERMITIDOS = {"meli.la", "mercadolivre.com.br"}
PADRAO_ITEM = re.compile(r"MLB[-_]?([0-9]{6,})", re.IGNORECASE)
API = "https://api.mercadolibre.com"


def dominio_permitido(url: str) -> bool:
    """Aceita meli.la, mercadolivre.com.br e seus subdomínios, sempre via HTTPS/HTTP."""
    partes = urlparse(url)
    if partes.scheme not in {"http", "https"}:
        return False
    host = (partes.hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)


class _RedirecionamentoSeguro(HTTPRedirectHandler):
    """Antes, só o link inicial era validado. Agora cada salto do redirecionamento também é."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not dominio_permitido(newurl):
            raise ValueError("O link redireciona para fora do Mercado Livre e foi bloqueado.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _obter_url_final(link: str) -> str:
    if not dominio_permitido(link):
        raise ValueError("Use um link de produto do Mercado Livre ou um link meli.la.")
    opener = build_opener(_RedirecionamentoSeguro)
    try:
        requisicao = Request(link, headers={"User-Agent": http.USER_AGENT})
        with opener.open(requisicao, timeout=12) as resposta:
            final = resposta.geturl()
    except (HTTPError, URLError) as erro:
        raise ValueError("Não foi possível abrir este link. Tente novamente mais tarde.") from erro
    if not dominio_permitido(final):
        raise ValueError("O link redireciona para fora do Mercado Livre e foi bloqueado.")
    return final


def extrair_item_id(link: str) -> str:
    """Obtém o identificador MLB de um link, sem ler o conteúdo da página."""
    direto = PADRAO_ITEM.findall(unquote(link))
    if direto and dominio_permitido(link) and "meli.la" not in link:
        return "MLB" + max(direto, key=len)
    url_final = unquote(_obter_url_final(link))
    encontrados = PADRAO_ITEM.findall(url_final)
    if not encontrados:
        raise ValueError("Este link não aponta para um produto específico. Abra o produto e use Compartilhar.")
    return "MLB" + max(encontrados, key=len)


def _cabecalhos() -> dict[str, str]:
    from src.services.meli_auth import obter_access_token

    token = obter_access_token()
    return {"Authorization": f"Bearer {token}"} if token else {}


def _consultar_api(caminho: str) -> dict:
    try:
        return http.requisitar_json("GET", f"{API}{caminho}", _cabecalhos())
    except ErroIntegracao as erro:
        raise ValueError("A API do Mercado Livre não retornou dados para este produto.") from erro


def link_afiliado(permalink: str) -> str:
    """Anexa os parâmetros de afiliado configurados (MELI_AFILIADO_PARAMS) ao link do produto."""
    if not settings.MELI_AFILIADO_PARAMS or not permalink:
        return permalink
    separador = "&" if "?" in permalink else "?"
    return f"{permalink}{separador}{settings.MELI_AFILIADO_PARAMS}"


def _avaliacoes(item_id: str) -> tuple[float, int]:
    try:
        dados = _consultar_api(f"/reviews/item/{item_id}")
    except ValueError:
        return 0.0, 0
    return float(dados.get("rating_average") or 0.0), int(dados.get("paging", {}).get("total", 0) or 0)


def _montar_oferta(item: dict, url: str, avaliacao: float, qtd: int) -> dict:
    preco_atual = float(item.get("price") or 0.0)
    preco_anterior = float(item.get("original_price") or preco_atual)
    return {
        "produto": item.get("title", "Produto sem título"),
        "preco_atual": preco_atual,
        "preco_anterior": preco_anterior,
        "avaliacao": avaliacao,
        "quantidade_avaliacoes": qtd,
        # A API não informa comissão; antes ficava sempre 0 e travava a nota em no máximo 85.
        "comissao": settings.MELI_COMISSAO_PADRAO,
        "fonte": "Mercado Livre",
        "item_id": item.get("id"),
        "url_afiliado": url,
        "imagem_url": (item.get("thumbnail") or "").replace("http://", "https://") or None,
    }


def importar_produto(link_afiliado_informado: str) -> dict:
    item_id = extrair_item_id(link_afiliado_informado)
    item = _consultar_api(f"/items/{item_id}")
    avaliacao, qtd = _avaliacoes(item_id)
    item.setdefault("id", item_id)
    return _montar_oferta(item, link_afiliado_informado, avaliacao, qtd)


def buscar_ofertas(palavra_chave: str, limite: int = 20) -> list[dict]:
    """Busca produtos por palavra-chave e devolve só os que têm preço original (estão em promoção)."""
    caminho = f"/sites/MLB/search?q={quote(palavra_chave)}&limit={min(max(limite, 1), 50)}"
    try:
        dados = http.requisitar_json("GET", f"{API}{caminho}", _cabecalhos())
    except ErroIntegracao as erro:
        raise ValueError(f"Busca no Mercado Livre falhou: {erro}") from erro

    ofertas = []
    for item in dados.get("results", []):
        if not item.get("original_price") or not item.get("price"):
            continue  # sem preço de referência não existe desconto a avaliar
        avaliacao, qtd = _avaliacoes(item["id"])
        url = link_afiliado(item.get("permalink", ""))
        ofertas.append(_montar_oferta(item, url, avaliacao, qtd))
    return ofertas
