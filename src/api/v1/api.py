from fastapi import APIRouter

from src.api.v1.auth import router as auth_router
from src.api.v1.ofertas import router as ofertas_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(ofertas_router)

