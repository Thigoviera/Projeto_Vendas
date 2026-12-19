"""Token OAuth do Mercado Livre com renovação automática.

O access token do ML expira em poucas horas e o refresh token muda a cada renovação.
Por isso o par atual fica salvo em data/meli_token.json (fora do git).

Configuração única:
1. Crie um app em https://developers.mercadolivre.com.br/devcenter
   (redirect URI sugerida: https://www.google.com)
2. Preencha MELI_CLIENT_ID, MELI_CLIENT_SECRET e MELI_REDIRECT_URI no .env
3. Rode: python scripts/meli_autorizar.py
"""

import json
import time
from urllib.parse import urlencode

from src.core.config import DATA_DIR, settings
from src.services import http
from src.services.http import ErroIntegracao

ARQUIVO_TOKEN = DATA_DIR / "meli_token.json"
URL_TOKEN = "https://api.mercadolibre.com/oauth/token"
URL_AUTORIZACAO = "https://auth.mercadolivre.com.br/authorization"
MARGEM_SEGUNDOS = 300


def oauth_configurado() -> bool:
    return bool(settings.MELI_CLIENT_ID and settings.MELI_CLIENT_SECRET)


def url_autorizacao() -> str:
    parametros = {
        "response_type": "code",
        "client_id": settings.MELI_CLIENT_ID,
        "redirect_uri": settings.MELI_REDIRECT_URI,
    }
    return f"{URL_AUTORIZACAO}?{urlencode(parametros)}"


def _pedir_token(dados: dict) -> dict:
    corpo = urlencode(dados).encode("utf-8")
    try:
        resposta = http.requisitar_json(
            "POST",
            URL_TOKEN,
            {"Content-Type": "application/x-www-form-urlencoded"},
            corpo_bruto=corpo,
        )
    except ErroIntegracao as erro:
        raise ValueError(f"Mercado Livre recusou o token: {erro}") from erro
    if not resposta.get("access_token"):
        raise ValueError(f"Resposta sem access_token: {resposta}")
    registro = {
        "access_token": resposta["access_token"],
        "refresh_token": resposta.get("refresh_token") or dados.get("refresh_token"),
        "expira_em": time.time() + int(resposta.get("expires_in", 21600)),
    }
    ARQUIVO_TOKEN.write_text(json.dumps(registro), encoding="utf-8")
    return registro


def trocar_codigo(codigo: str) -> dict:
    """Primeira autorização: troca o code da URL de retorno pelo par de tokens."""
    return _pedir_token({
        "grant_type": "authorization_code",
        "client_id": settings.MELI_CLIENT_ID,
        "client_secret": settings.MELI_CLIENT_SECRET,
        "code": codigo.strip(),
        "redirect_uri": settings.MELI_REDIRECT_URI,
    })


def _ler() -> dict | None:
    if ARQUIVO_TOKEN.exists():
        try:
            return json.loads(ARQUIVO_TOKEN.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return None


def obter_access_token() -> str | None:
    """Devolve um token válido, renovando se preciso. None se o OAuth não estiver configurado."""
    if not oauth_configurado():
        return settings.MELI_ACCESS_TOKEN  # compatibilidade: token fixo manual
    registro = _ler()
    if registro and registro.get("expira_em", 0) - MARGEM_SEGUNDOS > time.time():
        return registro["access_token"]
    refresh = (registro or {}).get("refresh_token") or settings.MELI_REFRESH_TOKEN
    if not refresh:
        raise ValueError("Mercado Livre sem autorização: rode python scripts/meli_autorizar.py")
    return _pedir_token({
        "grant_type": "refresh_token",
        "client_id": settings.MELI_CLIENT_ID,
        "client_secret": settings.MELI_CLIENT_SECRET,
        "refresh_token": refresh,
    })["access_token"]
