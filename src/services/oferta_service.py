from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.models.oferta import Oferta
from src.schemas.oferta import OfertaCreate, OfertaUpdate, OfertaMetricas
from src.services.analisador import calcular_metricas_oferta, carregar_produtos


def create_oferta(db: Session, usuario_id: int, oferta_in: OfertaCreate) -> Oferta:
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=oferta_in.preco_atual,
        preco_anterior=oferta_in.preco_anterior,
        avaliacao=oferta_in.avaliacao,
        quantidade_avaliacoes=oferta_in.quantidade_avaliacoes,
        comissao=oferta_in.comissao,
    )

    oferta = Oferta(
        usuario_id=usuario_id,
        produto=oferta_in.produto.strip(),
        preco_atual=oferta_in.preco_atual,
        preco_anterior=oferta_in.preco_anterior,
        desconto=desconto,
        avaliacao=oferta_in.avaliacao,
        quantidade_avaliacoes=oferta_in.quantidade_avaliacoes,
        comissao=oferta_in.comissao,
        pontos=pontos,
        classificacao=classificacao,
        fonte=oferta_in.fonte,
        item_id=oferta_in.item_id,
        url_afiliado=oferta_in.url_afiliado,
    )
    db.add(oferta)
    db.commit()
    db.refresh(oferta)
    return oferta


def list_ofertas(
    db: Session,
    usuario_id: int,
    status: str | None = None,
    busca: str | None = None,
) -> list[Oferta]:
    query = db.query(Oferta).filter(Oferta.usuario_id == usuario_id)

    if status and status.upper() in {"PUBLICAR", "ANALISAR", "NÃO PUBLICAR"}:
        query = query.filter(Oferta.classificacao == status.upper())

    if busca and busca.strip():
        termo = f"%{busca.strip()}%"
        query = query.filter(Oferta.produto.ilike(termo))

    return query.order_by(desc(Oferta.pontos), desc(Oferta.desconto)).all()


def get_oferta(db: Session, usuario_id: int, oferta_id: int) -> Oferta | None:
    return (
        db.query(Oferta)
        .filter(Oferta.id == oferta_id, Oferta.usuario_id == usuario_id)
        .first()
    )


def update_oferta(
    db: Session,
    usuario_id: int,
    oferta_id: int,
    oferta_in: OfertaUpdate,
) -> Oferta | None:
    oferta = get_oferta(db, usuario_id, oferta_id)
    if not oferta:
        return None

    dados = oferta_in.model_dump(exclude_unset=True)
    for campo, valor in dados.items():
        if valor is not None:
            setattr(oferta, campo, valor)

    # Recalcula desconto, pontos e classificação com os novos valores
    desconto, pontos, classificacao = calcular_metricas_oferta(
        preco_atual=oferta.preco_atual,
        preco_anterior=oferta.preco_anterior,
        avaliacao=oferta.avaliacao,
        quantidade_avaliacoes=oferta.quantidade_avaliacoes,
        comissao=oferta.comissao,
    )
    oferta.desconto = desconto
    oferta.pontos = pontos
    oferta.classificacao = classificacao

    db.commit()
    db.refresh(oferta)
    return oferta


def delete_oferta(db: Session, usuario_id: int, oferta_id: int) -> bool:
    oferta = get_oferta(db, usuario_id, oferta_id)
    if not oferta:
        return False
    db.delete(oferta)
    db.commit()
    return True


def get_metricas(db: Session, usuario_id: int) -> OfertaMetricas:
    ofertas = db.query(Oferta).filter(Oferta.usuario_id == usuario_id).all()
    total = len(ofertas)
    publicar = sum(1 for o in ofertas if o.classificacao == "PUBLICAR")
    analisar = sum(1 for o in ofertas if o.classificacao == "ANALISAR")
    nao_publicar = sum(1 for o in ofertas if o.classificacao == "NÃO PUBLICAR")
    melhor_desconto = max((o.desconto for o in ofertas), default=0.0)

    return OfertaMetricas(
        total_ofertas=total,
        prontas_publicar=publicar,
        em_analise=analisar,
        nao_publicar=nao_publicar,
        melhor_desconto=round(melhor_desconto, 1),
    )


def seed_default_offers_if_empty(db: Session, usuario_id: int) -> None:
    """Popula ofertas de exemplo a partir de data/produtos.json se o usuário não tiver ofertas."""
    contagem = db.query(Oferta).filter(Oferta.usuario_id == usuario_id).count()
    if contagem > 0:
        return

    caminho_json = Path(__file__).resolve().parent.parent.parent / "data" / "produtos.json"
    produtos = carregar_produtos(caminho_json)
    for p in produtos:
        oferta_in = OfertaCreate(
            produto=p["produto"],
            preco_atual=float(p["preco_atual"]),
            preco_anterior=float(p["preco_anterior"]),
            avaliacao=float(p.get("avaliacao", 0.0)),
            quantidade_avaliacoes=int(p.get("quantidade_avaliacoes", 0)),
            comissao=float(p.get("comissao", 0.0)),
            fonte=p.get("fonte", "Manual"),
            item_id=p.get("item_id"),
            url_afiliado=p.get("url_afiliado"),
        )
        create_oferta(db, usuario_id, oferta_in)

