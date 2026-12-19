import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

# Carrega arquivo .env se existir
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env")

DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Valores que já foram publicados no GitHub e por isso nunca podem ser usados.
_CHAVES_PROIBIDAS = {
    "",
    "chave_secreta_padrao_desenvolvimento_troque_em_producao",
}


def _lista(valor: str | None) -> list[str]:
    return [item.strip() for item in (valor or "").split(",") if item.strip()]


def _bool(valor: str | None, padrao: bool = False) -> bool:
    if valor is None or valor.strip() == "":
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _carregar_secret_key() -> str:
    """Usa SECRET_KEY do ambiente; se não houver, gera uma aleatória e guarda em data/.secret_key.

    Assim nenhum token é assinado com uma chave pública que está no repositório.
    """
    chave = os.getenv("SECRET_KEY", "").strip()
    if chave and chave not in _CHAVES_PROIBIDAS:
        if len(chave) < 32:
            raise RuntimeError("SECRET_KEY precisa ter pelo menos 32 caracteres.")
        return chave

    if os.getenv("APP_ENV", "development").lower() == "production":
        raise RuntimeError(
            "SECRET_KEY ausente ou insegura. Defina uma chave forte no .env antes de rodar em produção."
        )

    arquivo = DATA_DIR / ".secret_key"
    if arquivo.exists():
        return arquivo.read_text(encoding="utf-8").strip()
    chave = secrets.token_urlsafe(48)
    arquivo.write_text(chave, encoding="utf-8")
    try:
        arquivo.chmod(0o600)
    except OSError:
        pass
    return chave


class Settings:
    APP_ENV: str = os.getenv("APP_ENV", "development").lower()
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Ofertas Inteligentes")
    SECRET_KEY: str = _carregar_secret_key()
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'ofertas.db'}")

    # CORS: por padrão só o próprio servidor local. Em produção, liste os domínios do site.
    CORS_ORIGINS: list[str] = _lista(
        os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
    )

    # ----- Mercado Livre -----
    MELI_ACCESS_TOKEN: str | None = os.getenv("MELI_ACCESS_TOKEN") or None
    # OAuth com renovação automática (recomendado; o access token expira em horas)
    MELI_CLIENT_ID: str | None = os.getenv("MELI_CLIENT_ID") or None
    MELI_CLIENT_SECRET: str | None = os.getenv("MELI_CLIENT_SECRET") or None
    MELI_REDIRECT_URI: str = os.getenv("MELI_REDIRECT_URI", "https://www.google.com")
    MELI_REFRESH_TOKEN: str | None = os.getenv("MELI_REFRESH_TOKEN") or None
    # A API do ML não informa a comissão de afiliado; use a sua taxa média (%).
    MELI_COMISSAO_PADRAO: float = float(os.getenv("MELI_COMISSAO_PADRAO", "0") or 0)
    # Parâmetros de afiliado anexados ao link (ex.: "matt_tool=123&matt_word=meutag").
    MELI_AFILIADO_PARAMS: str = os.getenv("MELI_AFILIADO_PARAMS", "").strip().lstrip("?&")

    # ----- Shopee (programa de afiliados) -----
    SHOPEE_APP_ID: str | None = os.getenv("SHOPEE_APP_ID") or None
    SHOPEE_APP_SECRET: str | None = os.getenv("SHOPEE_APP_SECRET") or None
    SHOPEE_API_URL: str = os.getenv(
        "SHOPEE_API_URL", "https://open-api.affiliate.shopee.com.br/graphql"
    )

    # ----- Robô de ofertas -----
    ROBO_USUARIO_EMAIL: str | None = os.getenv("ROBO_USUARIO_EMAIL") or None
    ROBO_PALAVRAS_CHAVE: list[str] = _lista(os.getenv("ROBO_PALAVRAS_CHAVE"))
    ROBO_FONTES: list[str] = [f.lower() for f in _lista(os.getenv("ROBO_FONTES", "mercadolivre,shopee"))]
    ROBO_ITENS_POR_BUSCA: int = int(os.getenv("ROBO_ITENS_POR_BUSCA", "20"))
    ROBO_INTERVALO_MINUTOS: int = int(os.getenv("ROBO_INTERVALO_MINUTOS", "30"))
    # "automatico" envia de verdade; "simulacao" só registra o que enviaria.
    ROBO_MODO: str = os.getenv("ROBO_MODO", "automatico").strip().lower()
    ROBO_PONTUACAO_MINIMA: int = int(os.getenv("ROBO_PONTUACAO_MINIMA", "75"))
    ROBO_MAX_POSTS_POR_HORA: int = int(os.getenv("ROBO_MAX_POSTS_POR_HORA", "6"))
    ROBO_DIAS_SEM_REPETIR: int = int(os.getenv("ROBO_DIAS_SEM_REPETIR", "7"))
    ROBO_DESCONTO_MAXIMO_CONFIAVEL: float = float(os.getenv("ROBO_DESCONTO_MAXIMO_CONFIAVEL", "80"))
    # Ritmo de publicação: no máximo N posts por dia, espalhados entre HORA_INICIO e HORA_FIM.
    ROBO_MAX_POSTS_POR_DIA: int = int(os.getenv("ROBO_MAX_POSTS_POR_DIA", "15"))
    ROBO_HORA_INICIO: int = int(os.getenv("ROBO_HORA_INICIO", "8"))
    ROBO_HORA_FIM: int = int(os.getenv("ROBO_HORA_FIM", "22"))
    ROBO_FUSO: str = os.getenv("ROBO_FUSO", "America/Sao_Paulo")

    # ----- Telegram -----
    TELEGRAM_BOT_TOKEN: str | None = os.getenv("TELEGRAM_BOT_TOKEN") or None
    TELEGRAM_CHAT_ID: str | None = os.getenv("TELEGRAM_CHAT_ID") or None

    # ----- WhatsApp (provedor: "zapi" ou "evolution") -----
    WHATSAPP_PROVEDOR: str = os.getenv("WHATSAPP_PROVEDOR", "").strip().lower()
    WHATSAPP_GRUPO_ID: str | None = os.getenv("WHATSAPP_GRUPO_ID") or None
    ZAPI_INSTANCE_ID: str | None = os.getenv("ZAPI_INSTANCE_ID") or None
    ZAPI_TOKEN: str | None = os.getenv("ZAPI_TOKEN") or None
    ZAPI_CLIENT_TOKEN: str | None = os.getenv("ZAPI_CLIENT_TOKEN") or None
    EVOLUTION_URL: str | None = (os.getenv("EVOLUTION_URL") or "").rstrip("/") or None
    EVOLUTION_INSTANCIA: str | None = os.getenv("EVOLUTION_INSTANCIA") or None
    EVOLUTION_API_KEY: str | None = os.getenv("EVOLUTION_API_KEY") or None


settings = Settings()
