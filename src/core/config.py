import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega arquivo .env se existir
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Ofertas Inteligentes")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "chave_secreta_padrao_desenvolvimento_troque_em_producao")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'data' / 'ofertas.db'}")
    
    MELI_ACCESS_TOKEN: str | None = os.getenv("MELI_ACCESS_TOKEN", None)


settings = Settings()

# Garante que a pasta data/ exista se for SQLite
if settings.DATABASE_URL.startswith("sqlite"):
    (ROOT_DIR / "data").mkdir(parents=True, exist_ok=True)

