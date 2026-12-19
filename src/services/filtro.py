"""Filtro que decide se uma oferta pode ir para o grupo sem revisão humana.

Camadas, em ordem:
1. Dados completos (nome, preço, link, id).
2. Desconto acima do limite confiável = suspeito (preço "de" inflado).
3. Histórico: se já vimos o item por um preço parecido, o desconto anunciado é falso.
4. Pontuação mínima (desconto, avaliação, prova social, comissão).
5. Não repetir a mesma oferta dentro de N dias, a menos que o preço tenha caído.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from statistics import median

from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.robo import HistoricoPreco, Publicacao
from src.services.analisador import calcular_metricas_oferta

DIAS_HISTORICO = 30
MINIMO_OBSERVACOES = 3


@dataclass
class Resultado:
    aprovada: bool
    motivo: str
    desconto: float = 0.0
    pontos: int = 0
    classificacao: str = "NÃO PUBLICAR"
    detalhes: dict = field(default_factory=dict)


def _naive(dt: datetime) -> datetime:
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


def precos_anteriores(db: Session, item_id: str, agora: datetime) -> list[float]:
    desde = _naive(agora - timedelta(days=DIAS_HISTORICO))
    linhas = (
        db.query(HistoricoPreco.preco)
        .filter(HistoricoPreco.item_id == item_id, HistoricoPreco.visto_em >= desde)
        .all()
    )
    return [linha[0] for linha in linhas]


def status_que_contam() -> set[str]:
    return {"enviado", "simulado"} if settings.ROBO_MODO == "simulacao" else {"enviado"}


def ultima_publicacao(db: Session, item_id: str, agora: datetime) -> Publicacao | None:
    desde = _naive(agora - timedelta(days=settings.ROBO_DIAS_SEM_REPETIR))
    return (
        db.query(Publicacao)
        .filter(
            Publicacao.item_id == item_id,
            Publicacao.status.in_(status_que_contam()),
            Publicacao.criado_em >= desde,
        )
        .order_by(Publicacao.criado_em.desc())
        .first()
    )


def avaliar(db: Session, oferta: dict, agora: datetime | None = None) -> Resultado:
    agora = agora or datetime.now(timezone.utc)

    # 1. Dados completos
    faltando = [c for c in ("produto", "item_id", "url_afiliado") if not oferta.get(c)]
    if faltando:
        return Resultado(False, f"dados incompletos: {', '.join(faltando)}")
    try:
        desconto, pontos, classificacao = calcular_metricas_oferta(
            preco_atual=oferta["preco_atual"],
            preco_anterior=oferta["preco_anterior"],
            avaliacao=oferta.get("avaliacao", 0),
            quantidade_avaliacoes=oferta.get("quantidade_avaliacoes", 0),
            comissao=oferta.get("comissao", 0),
        )
    except (KeyError, TypeError, ValueError):
        return Resultado(False, "preço inválido")

    base = {"desconto": desconto, "pontos": pontos, "classificacao": classificacao}

    # 2. Desconto bom demais para ser verdade
    if desconto > settings.ROBO_DESCONTO_MAXIMO_CONFIAVEL:
        return Resultado(False, f"preço suspeito: {desconto:.0f}% de desconto", **base)

    # 3. Histórico de preço
    historico = precos_anteriores(db, oferta["item_id"], agora)
    if len(historico) >= MINIMO_OBSERVACOES:
        referencia = median(historico)
        desconto_real = max(0.0, (referencia - oferta["preco_atual"]) / referencia * 100)
        if desconto >= 10 and desconto_real < desconto / 2:
            return Resultado(
                False,
                f"desconto inflado: anuncia {desconto:.0f}%, mas o preço habitual é "
                f"{referencia:.2f} (desconto real {desconto_real:.0f}%)",
                detalhes={"preco_habitual": referencia},
                **base,
            )

    # 4. Pontuação
    if pontos < settings.ROBO_PONTUACAO_MINIMA:
        return Resultado(False, f"pontuação baixa: {pontos}", **base)

    # 5. Repetição
    anterior = ultima_publicacao(db, oferta["item_id"], agora)
    if anterior and oferta["preco_atual"] >= anterior.preco * 0.97:
        return Resultado(False, "já publicada recentemente", **base)

    return Resultado(True, "aprovada", **base)
