from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from src.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Oferta(Base):
    __tablename__ = "ofertas"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    produto = Column(String(500), nullable=False)
    preco_atual = Column(Float, nullable=False)
    preco_anterior = Column(Float, nullable=False)
    desconto = Column(Float, nullable=False, default=0.0)
    
    avaliacao = Column(Float, nullable=False, default=0.0)
    quantidade_avaliacoes = Column(Integer, nullable=False, default=0)
    comissao = Column(Float, nullable=False, default=0.0)
    
    pontos = Column(Integer, nullable=False, default=0)
    classificacao = Column(String(50), nullable=False, default="ANALISAR")
    
    fonte = Column(String(100), nullable=False, default="Manual")
    item_id = Column(String(100), nullable=True)
    url_afiliado = Column(String(1000), nullable=True)
    
    criado_em = Column(DateTime, default=utcnow, nullable=False)
    atualizado_em = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    usuario = relationship("User", back_populates="ofertas")

