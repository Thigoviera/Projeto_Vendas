from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.v1.api import api_router
from src.core.config import settings
from src.core.database import init_db

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicializa as tabelas do banco de dados na inicialização
    init_db()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API SaaS do Analisador e Central de Ofertas para Afiliados",
    version="1.0.0",
    lifespan=lifespan,
)

# Configuração de CORS
app.add_middleware(
    CORSMiddleware,
    # Antes: qualquer site com credenciais. Agora só as origens configuradas em CORS_ORIGINS.
    # O token viaja no cabeçalho Authorization, então cookies não são necessários.
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rotas de API
app.include_router(api_router, prefix="/api/v1")

# Servir arquivos estáticos do frontend
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
