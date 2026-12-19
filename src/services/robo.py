"""Robô de ofertas: busca → filtra → salva no painel → publica nos grupos.

Rodar uma vez:      python main.py --robo-uma-vez
Rodar para sempre:  python main.py --robo
"""

import logging
import math
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.database import SessionLocal, init_db
from src.models.oferta import Oferta
from src.models.robo import HistoricoPreco, Publicacao
from src.models.user import User
from src.schemas.oferta import OfertaCreate
from src.services import filtro, mercado_livre, shopee
from src.services.oferta_service import create_oferta
from src.services.publicadores import publicadores_ativos

log = logging.getLogger("robo")

Buscador = Callable[[str, int], list[dict]]

BUSCADORES_PADRAO: dict[str, Buscador] = {
    "mercadolivre": mercado_livre.buscar_ofertas,
    "shopee": shopee.buscar_ofertas,
}


def _naive(dt: datetime) -> datetime:
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


def coletar(buscadores: dict[str, Buscador], relatorio: dict) -> list[dict]:
    vistos: dict[str, dict] = {}
    for fonte in settings.ROBO_FONTES:
        buscar = buscadores.get(fonte)
        if not buscar:
            relatorio["erros"].append(f"fonte desconhecida: {fonte}")
            continue
        if fonte == "shopee" and buscar is shopee.buscar_ofertas and not shopee.configurada():
            relatorio["erros"].append("shopee: sem SHOPEE_APP_ID/SHOPEE_APP_SECRET, pulando")
            continue
        for palavra in settings.ROBO_PALAVRAS_CHAVE:
            try:
                for oferta in buscar(palavra, settings.ROBO_ITENS_POR_BUSCA):
                    if oferta.get("item_id"):
                        vistos.setdefault(oferta["item_id"], oferta)
            except Exception as erro:  # uma fonte fora do ar não derruba o ciclo
                relatorio["erros"].append(f"{fonte} '{palavra}': {erro}")
    return list(vistos.values())


def _salvar_no_painel(db: Session, usuario_id: int, oferta: dict) -> Oferta:
    existente = (
        db.query(Oferta)
        .filter(Oferta.usuario_id == usuario_id, Oferta.item_id == oferta["item_id"])
        .first()
    )
    if existente:
        for campo in ("produto", "preco_atual", "preco_anterior", "avaliacao",
                      "quantidade_avaliacoes", "comissao", "url_afiliado"):
            setattr(existente, campo, oferta[campo])
        existente.desconto = oferta["desconto"]
        existente.pontos = oferta["pontos"]
        existente.classificacao = oferta["classificacao"]
        db.commit()
        return existente
    dados = {k: oferta[k] for k in OfertaCreate.model_fields if k in oferta}
    return create_oferta(db, usuario_id, OfertaCreate(**dados))


def _posts_desde(db: Session, desde: datetime) -> int:
    return (
        db.query(Publicacao.item_id)
        .filter(Publicacao.criado_em >= _naive(desde), Publicacao.status.in_(filtro.status_que_contam()))
        .distinct()
        .count()
    )


def _fuso():
    try:
        return ZoneInfo(settings.ROBO_FUSO)
    except ZoneInfoNotFoundError:  # Windows sem o pacote tzdata
        return timezone(timedelta(hours=-3))


def vagas_agora(db: Session, agora: datetime) -> tuple[int, str]:
    """Quantos posts ainda cabem neste ciclo e qual limite está segurando.

    Os posts do dia são espalhados de forma uniforme entre ROBO_HORA_INICIO e ROBO_HORA_FIM:
    na metade da janela, no máximo metade da cota diária pode ter saído.
    """
    local = agora.astimezone(_fuso())
    inicio = local.replace(hour=settings.ROBO_HORA_INICIO, minute=0, second=0, microsecond=0)
    fim = local.replace(hour=settings.ROBO_HORA_FIM, minute=0, second=0, microsecond=0)
    if not (inicio <= local < fim):
        return 0, "fora do horário"

    meia_noite = local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    hoje = _posts_desde(db, meia_noite)
    janela = (fim - inicio).total_seconds()
    decorrido = (local - inicio).total_seconds() + 30 * 60  # meia hora de folga por ciclo
    meta_ate_agora = min(settings.ROBO_MAX_POSTS_POR_DIA,
                         math.ceil(settings.ROBO_MAX_POSTS_POR_DIA * decorrido / janela))
    vagas_dia = max(0, meta_ate_agora - hoje)

    vagas_hora = max(0, settings.ROBO_MAX_POSTS_POR_HORA - _posts_desde(db, agora - timedelta(hours=1)))
    if vagas_hora <= vagas_dia:
        return vagas_hora, "limite por hora"
    return vagas_dia, "limite do dia"


def executar_ciclo(
    db: Session,
    buscadores: dict[str, Buscador] | None = None,
    publicadores: list | None = None,
    agora: datetime | None = None,
) -> dict:
    agora = agora or datetime.now(timezone.utc)
    buscadores = buscadores or BUSCADORES_PADRAO
    publicadores = publicadores if publicadores is not None else publicadores_ativos()
    relatorio = {"coletadas": 0, "aprovadas": 0, "publicadas": 0, "rejeitadas": {}, "erros": []}

    if not settings.ROBO_USUARIO_EMAIL:
        raise RuntimeError("Defina ROBO_USUARIO_EMAIL no .env (a conta dona das ofertas do robô).")
    usuario = db.query(User).filter(User.email == settings.ROBO_USUARIO_EMAIL.strip().lower()).first()
    if not usuario:
        raise RuntimeError(f"Usuário {settings.ROBO_USUARIO_EMAIL} não existe. Crie a conta no painel primeiro.")
    if not settings.ROBO_PALAVRAS_CHAVE:
        raise RuntimeError("Defina ROBO_PALAVRAS_CHAVE no .env (ex.: fone bluetooth,air fryer).")
    if settings.ROBO_MODO == "automatico" and not publicadores:
        relatorio["erros"].append("nenhum canal configurado (Telegram/WhatsApp): nada será enviado")

    candidatas = coletar(buscadores, relatorio)
    relatorio["coletadas"] = len(candidatas)

    aprovadas = []
    for oferta in candidatas:
        resultado = filtro.avaliar(db, oferta, agora)
        # registra o preço depois de avaliar, para o histórico não contaminar a própria avaliação
        db.add(HistoricoPreco(item_id=oferta["item_id"], fonte=oferta["fonte"],
                              preco=oferta["preco_atual"], visto_em=_naive(agora)))
        oferta.update(desconto=resultado.desconto, pontos=resultado.pontos,
                      classificacao=resultado.classificacao)
        if resultado.aprovada:
            aprovadas.append(oferta)
        else:
            chave = resultado.motivo.split(":")[0]
            relatorio["rejeitadas"][chave] = relatorio["rejeitadas"].get(chave, 0) + 1
    db.commit()
    relatorio["aprovadas"] = len(aprovadas)

    vagas, motivo_limite = vagas_agora(db, agora)
    aprovadas.sort(key=lambda o: (o["pontos"], o["desconto"]), reverse=True)
    if len(aprovadas) > vagas:
        relatorio["rejeitadas"][motivo_limite] = len(aprovadas) - vagas

    for oferta in aprovadas[:vagas]:
        registro = _salvar_no_painel(db, usuario.id, oferta)
        enviada = False
        if settings.ROBO_MODO == "simulacao":
            db.add(Publicacao(oferta_id=registro.id, item_id=oferta["item_id"], canal="simulacao",
                              status="simulado", preco=oferta["preco_atual"], criado_em=_naive(agora)))
            log.info("[SIMULAÇÃO] enviaria: %s (%s pts)", oferta["produto"], oferta["pontos"])
            enviada = True
        else:
            for canal in publicadores:
                try:
                    canal.enviar(oferta)
                    status, erro = "enviado", None
                    enviada = True
                except Exception as e:
                    status, erro = "erro", str(e)[:500]
                    relatorio["erros"].append(f"{canal.nome}: {erro}")
                db.add(Publicacao(oferta_id=registro.id, item_id=oferta["item_id"], canal=canal.nome,
                                  status=status, preco=oferta["preco_atual"], erro=erro,
                                  criado_em=_naive(agora)))
        db.commit()
        if enviada:
            relatorio["publicadas"] += 1
    return relatorio


def _rodar_ciclo_isolado() -> dict:
    db = SessionLocal()
    try:
        relatorio = executar_ciclo(db)
    finally:
        db.close()
    log.info(
        "ciclo: %(coletadas)s coletadas, %(aprovadas)s aprovadas, %(publicadas)s publicadas", relatorio
    )
    if relatorio["rejeitadas"]:
        log.info("rejeitadas: %s", relatorio["rejeitadas"])
    for erro in relatorio["erros"]:
        log.warning(erro)
    return relatorio


def rodar(para_sempre: bool = True) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    init_db()
    log.info("Robô iniciado | modo=%s | fontes=%s | canais=%s",
             settings.ROBO_MODO, settings.ROBO_FONTES, [p.nome for p in publicadores_ativos()])
    while True:
        try:
            _rodar_ciclo_isolado()
        except RuntimeError as erro:
            log.error(str(erro))
            return
        except Exception:
            log.exception("falha inesperada no ciclo; tentando de novo no próximo intervalo")
        if not para_sempre:
            return
        time.sleep(max(1, settings.ROBO_INTERVALO_MINUTOS) * 60)
