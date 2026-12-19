"""Autoriza o robô na sua conta do Mercado Livre (só precisa rodar uma vez).

Uso: python scripts/meli_autorizar.py
"""

import sys
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services import meli_auth  # noqa: E402

if not meli_auth.oauth_configurado():
    sys.exit("Preencha MELI_CLIENT_ID e MELI_CLIENT_SECRET no .env antes (veja o README).")

url = meli_auth.url_autorizacao()
print("1) Vou abrir esta página. Faça login e clique em 'Permitir':\n   " + url)
webbrowser.open(url)
print("2) Você será levado para a redirect URI. Copie o endereço COMPLETO da barra do navegador.")
retorno = input("Cole aqui o endereço (ou só o code): ").strip()
codigo = parse_qs(urlparse(retorno).query).get("code", [retorno])[0]
meli_auth.trocar_codigo(codigo)
print("Pronto! Token salvo em data/meli_token.json e será renovado automaticamente.")
