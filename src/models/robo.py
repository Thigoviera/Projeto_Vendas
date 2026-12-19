from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String, Text

from src.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class HistoricoPreco(Base):
    """Cada preço observado pelo robô. Serve para detectar desconto inflado."""

    __tablename__ = "historico_precos"

    id = Column(Integer, primary_key=True)
    item_id = Column(String(100), nullable=False)
    fonte = Column(String(100), nullable=False)
    preco = Column(Float, nullable=False)
    visto_em = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (Index("ix_historico_item_data", "item_id", "visto_em"),)


class Publicacao(Base):
    """Registro de cada envio (ou tentativa) para um canal."""

    __tablename__ = "publicacoes"

    id = Column(Integer, primary_key=True)
    oferta_id = Column(Integer, ForeignKey("ofertas.id", ondelete="SET NULL"), nullable=True)
    item_id = Column(String(100), nullable=False, index=True)
    canal = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False)  # enviado | simulado | erro
    preco = Column(Float, nullable=False)
    erro = Column(Text, nullable=True)
    criado_em = Column(DateTime, default=utcnow, nullable=False, index=True)
