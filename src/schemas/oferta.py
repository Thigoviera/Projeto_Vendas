from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OfertaBase(BaseModel):
    produto: str = Field(..., min_length=1, max_length=500, description="Nome ou título do produto")
    preco_atual: float = Field(..., gt=0, description="Preço atual em promoção")
    preco_anterior: float = Field(..., gt=0, description="Preço anterior ou de referência")
    avaliacao: float = Field(0.0, ge=0.0, le=5.0, description="Nota média de 0 a 5")
    quantidade_avaliacoes: int = Field(0, ge=0, description="Total de avaliações recebidas")
    comissao: float = Field(0.0, ge=0.0, le=100.0, description="Percentual de comissão de afiliado (0 a 100%)")
    fonte: str = Field("Manual", description="Origem da oferta (ex: Mercado Livre, Shopee, Manual)")
    item_id: str | None = Field(None, description="Identificador único no marketplace")
    url_afiliado: str | None = Field(None, description="Link de afiliado ou link direto")


class OfertaCreate(OfertaBase):
    pass


class OfertaUpdate(BaseModel):
    produto: str | None = Field(None, min_length=1, max_length=500)
    preco_atual: float | None = Field(None, gt=0)
    preco_anterior: float | None = Field(None, gt=0)
    avaliacao: float | None = Field(None, ge=0.0, le=5.0)
    quantidade_avaliacoes: int | None = Field(None, ge=0)
    comissao: float | None = Field(None, ge=0.0, le=100.0)
    fonte: str | None = None
    url_afiliado: str | None = None


class OfertaResponse(OfertaBase):
    id: int
    usuario_id: int
    desconto: float
    pontos: int
    classificacao: str
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class OfertaMetricas(BaseModel):
    total_ofertas: int
    prontas_publicar: int
    em_analise: int
    nao_publicar: int
    melhor_desconto: float


class ImportarLinksRequest(BaseModel):
    links: list[str] = Field(..., max_length=20, description="Lista de até 20 links")


class ImportarLinkItem(BaseModel):
    ok: bool
    produto: OfertaCreate | None = None
    link: str | None = None
    erro: str | None = None


class SalvarImportacoesRequest(BaseModel):
    produtos: list[OfertaCreate]

