from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.api.deps import get_current_user, get_db
from src.models.user import User
from src.schemas.oferta import (
    ImportarLinkItem,
    ImportarLinksRequest,
    OfertaCreate,
    OfertaMetricas,
    OfertaResponse,
    OfertaUpdate,
    SalvarImportacoesRequest,
)
from src.services.mercado_livre import importar_produto
from src.services.oferta_service import (
    create_oferta,
    delete_oferta,
    get_metricas,
    get_oferta,
    list_ofertas,
    update_oferta,
)

router = APIRouter(prefix="/ofertas", tags=["Ofertas"])


@router.get("/metricas", response_model=OfertaMetricas)
def obter_metricas(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retorna o resumo estatístico das ofertas do usuário logado."""
    return get_metricas(db, current_user.id)


@router.get("/", response_model=list[OfertaResponse])
def listar_ofertas(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status_filtro: str | None = Query(None, alias="status", description="Filtrar por status: PUBLICAR, ANALISAR, NÃO PUBLICAR"),
    busca: str | None = Query(None, description="Busca por termo no nome do produto"),
):
    """Lista todas as ofertas do usuário autenticado ordenadas pelo ranking de pontuação."""
    ofertas = list_ofertas(db, current_user.id, status=status_filtro, busca=busca)
    return [OfertaResponse.model_validate(o) for o in ofertas]


@router.post("/", response_model=OfertaResponse, status_code=status.HTTP_201_CREATED)
def criar_oferta(
    oferta_in: OfertaCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Cadastra manualmente uma nova oferta e calcula sua pontuação automaticamente."""
    try:
        oferta = create_oferta(db, current_user.id, oferta_in)
        return OfertaResponse.model_validate(oferta)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{oferta_id}", response_model=OfertaResponse)
def obter_oferta(
    oferta_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retorna os dados detalhados de uma oferta específica pertencente ao usuário."""
    oferta = get_oferta(db, current_user.id, oferta_id)
    if not oferta:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Oferta não encontrada.")
    return OfertaResponse.model_validate(oferta)


@router.put("/{oferta_id}", response_model=OfertaResponse)
def atualizar_oferta(
    oferta_id: int,
    oferta_in: OfertaUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Atualiza dados de uma oferta e recalcula desconto, pontuação e status."""
    oferta_existente = get_oferta(db, current_user.id, oferta_id)
    if not oferta_existente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Oferta não encontrada.")

    try:
        oferta = update_oferta(db, current_user.id, oferta_id, oferta_in)
        return OfertaResponse.model_validate(oferta)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{oferta_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_oferta(
    oferta_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Exclui uma oferta do usuário."""
    removido = delete_oferta(db, current_user.id, oferta_id)
    if not removido:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Oferta não encontrada.")
    return None


@router.post("/importar-links", response_model=list[ImportarLinkItem])
def consultar_links(
    requisicao: ImportarLinksRequest,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Consulta dados públicos de uma lista de até 20 links do Mercado Livre."""
    resultado: list[ImportarLinkItem] = []
    links = requisicao.links[:20]

    for link in links:
        link_str = link.strip()
        if not link_str:
            continue
        try:
            dados = importar_produto(link_str)
            oferta_item = OfertaCreate(**dados)
            resultado.append(ImportarLinkItem(ok=True, produto=oferta_item))
        except ValueError as erro:
            resultado.append(ImportarLinkItem(ok=False, link=link_str, erro=str(erro)))
        except Exception:
            resultado.append(
                ImportarLinkItem(
                    ok=False,
                    link=link_str,
                    erro="Erro inesperado ao consultar este produto.",
                )
            )

    return resultado


@router.post("/salvar-importacoes", response_model=list[OfertaResponse], status_code=status.HTTP_201_CREATED)
def salvar_importacoes(
    requisicao: SalvarImportacoesRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Adiciona em lote ofertas previamente importadas e confirmadas pelo usuário."""
    salvas: list[OfertaResponse] = []
    for oferta_in in requisicao.produtos:
        try:
            oferta = create_oferta(db, current_user.id, oferta_in)
            salvas.append(OfertaResponse.model_validate(oferta))
        except Exception:
            continue
    return salvas

