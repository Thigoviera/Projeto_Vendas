"""Envio das ofertas aprovadas para o grupo do Telegram e/ou do WhatsApp."""

from html import escape

from src.core.config import settings
from src.services import http
from src.services.http import ErroIntegracao


def _reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar_mensagem(oferta: dict, formato: str = "texto") -> str:
    """formato: 'html' para Telegram, 'texto' para WhatsApp (negrito com *)."""
    nome = oferta["produto"]
    b = (lambda t: f"<b>{escape(t)}</b>") if formato == "html" else (lambda t: f"*{t}*")
    linhas = [
        f"🔥 {b(nome)}",
        "",
        f"De {_reais(oferta['preco_anterior'])} por {b(_reais(oferta['preco_atual']))}",
        f"📉 {oferta['desconto']:.0f}% de desconto",
    ]
    if oferta.get("avaliacao"):
        linhas.append(f"⭐ {oferta['avaliacao']:.1f}")
    linhas += ["", f"🛒 {oferta['fonte']}: {oferta['url_afiliado']}"]
    return "\n".join(linhas)


class Telegram:
    nome = "telegram"

    def configurado(self) -> bool:
        return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)

    def enviar(self, oferta: dict) -> None:
        base = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"
        texto = montar_mensagem(oferta, "html")
        if oferta.get("imagem_url") and len(texto) <= 1024:
            metodo, corpo = "sendPhoto", {"photo": oferta["imagem_url"], "caption": texto}
        else:
            metodo, corpo = "sendMessage", {"text": texto, "disable_web_page_preview": False}
        corpo.update({"chat_id": settings.TELEGRAM_CHAT_ID, "parse_mode": "HTML"})
        resposta = http.requisitar_json("POST", f"{base}/{metodo}", corpo=corpo)
        if not resposta.get("ok"):
            raise ErroIntegracao(f"Telegram recusou: {resposta.get('description')}")


class WhatsApp:
    """WhatsApp não tem API oficial simples para grupos; usamos Z-API ou Evolution API.

    Atenção: ambos funcionam via WhatsApp Web (não oficial). Há risco de bloqueio do número.
    """

    nome = "whatsapp"

    def configurado(self) -> bool:
        if not settings.WHATSAPP_GRUPO_ID:
            return False
        if settings.WHATSAPP_PROVEDOR == "zapi":
            return bool(settings.ZAPI_INSTANCE_ID and settings.ZAPI_TOKEN)
        if settings.WHATSAPP_PROVEDOR == "evolution":
            return bool(settings.EVOLUTION_URL and settings.EVOLUTION_INSTANCIA and settings.EVOLUTION_API_KEY)
        return False

    def enviar(self, oferta: dict) -> None:
        texto = montar_mensagem(oferta, "texto")
        if settings.WHATSAPP_PROVEDOR == "zapi":
            url = (
                f"https://api.z-api.io/instances/{settings.ZAPI_INSTANCE_ID}"
                f"/token/{settings.ZAPI_TOKEN}/send-text"
            )
            cabecalhos = {"Client-Token": settings.ZAPI_CLIENT_TOKEN} if settings.ZAPI_CLIENT_TOKEN else {}
            http.requisitar_json(
                "POST", url, cabecalhos, corpo={"phone": settings.WHATSAPP_GRUPO_ID, "message": texto}
            )
        elif settings.WHATSAPP_PROVEDOR == "evolution":
            url = f"{settings.EVOLUTION_URL}/message/sendText/{settings.EVOLUTION_INSTANCIA}"
            http.requisitar_json(
                "POST",
                url,
                {"apikey": settings.EVOLUTION_API_KEY},
                corpo={"number": settings.WHATSAPP_GRUPO_ID, "text": texto},
            )
        else:
            raise ErroIntegracao("WHATSAPP_PROVEDOR deve ser 'zapi' ou 'evolution'.")


def publicadores_ativos() -> list:
    return [p for p in (Telegram(), WhatsApp()) if p.configurado()]
