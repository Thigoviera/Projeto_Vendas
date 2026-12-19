"""Cliente HTTP mínimo (biblioteca padrão) usado por todas as integrações.

Fica isolado aqui para que os testes possam substituir `requisitar_json` sem rede.
"""

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

USER_AGENT = "OfertasInteligentes/1.0"


class ErroIntegracao(Exception):
    """Falha ao falar com uma API externa."""


def requisitar_json(
    metodo: str,
    url: str,
    cabecalhos: dict[str, str] | None = None,
    corpo: Any = None,
    timeout: int = 15,
    corpo_bruto: bytes | None = None,
) -> Any:
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT, **(cabecalhos or {})}
    dados = corpo_bruto
    if corpo is not None and dados is None:
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    requisicao = Request(url, data=dados, headers=headers, method=metodo.upper())
    try:
        with urlopen(requisicao, timeout=timeout) as resposta:
            texto = resposta.read().decode("utf-8")
    except HTTPError as erro:
        detalhe = ""
        try:
            detalhe = erro.read().decode("utf-8")[:300]
        except Exception:
            pass
        raise ErroIntegracao(f"HTTP {erro.code} em {url.split('?')[0]}: {detalhe}") from erro
    except URLError as erro:
        raise ErroIntegracao(f"Sem conexão com {url.split('?')[0]}: {erro.reason}") from erro
    if not texto:
        return {}
    try:
        return json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ErroIntegracao(f"Resposta não é JSON em {url.split('?')[0]}") from erro
