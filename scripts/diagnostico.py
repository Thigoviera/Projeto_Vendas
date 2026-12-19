"""Testa as integrações reais (Shopee, Mercado Livre, Telegram) sem publicar nada.

Uso: python scripts/diagnostico.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.config import settings  # noqa: E402
from src.services import meli_auth, mercado_livre, publicadores, shopee  # noqa: E402

PALAVRA = (settings.ROBO_PALAVRAS_CHAVE or ["fone bluetooth"])[0]


def mostrar(nome, ofertas):
    print(f"[OK] {nome}: {len(ofertas)} ofertas para '{PALAVRA}'")
    for o in ofertas[:3]:
        print(f"     - {o['produto'][:60]} | R$ {o['preco_atual']} (de {o['preco_anterior']}) "
              f"| nota {o['avaliacao']} | {o['quantidade_avaliacoes']} aval/vendas | comissao {o['comissao']}%")
        print(f"       {o['url_afiliado'][:110]}")


print(f"Python {sys.version.split()[0]}")
print(f"Shopee configurada: {shopee.configurada()} | ML OAuth: {meli_auth.oauth_configurado()} | token ML fixo: {bool(settings.MELI_ACCESS_TOKEN)}")
print(f"Canais configurados: {[p.nome for p in publicadores.publicadores_ativos()] or 'nenhum'}")
print()

try:
    mostrar("Shopee", shopee.buscar_ofertas(PALAVRA, 5))
except Exception as erro:
    print(f"[ERRO] Shopee: {erro}")

try:
    mostrar("Mercado Livre", mercado_livre.buscar_ofertas(PALAVRA, 10))
except Exception as erro:
    print(f"[ERRO] Mercado Livre: {erro}")
