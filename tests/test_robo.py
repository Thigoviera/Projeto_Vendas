from datetime import datetime, timedelta, timezone

import pytest

from src.core.config import settings
from src.models.robo import HistoricoPreco, Publicacao
from src.models.user import User
from src.services import filtro, publicadores, robo, shopee
from src.services.mercado_livre import dominio_permitido

AGORA = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)


def oferta(item_id="MLB1", preco=100.0, anterior=200.0, **extra):
    base = {
        "produto": f"Produto {item_id}",
        "preco_atual": preco,
        "preco_anterior": anterior,
        "avaliacao": 4.9,
        "quantidade_avaliacoes": 2000,
        "comissao": 10.0,
        "fonte": "Mercado Livre",
        "item_id": item_id,
        "url_afiliado": f"https://mercadolivre.com.br/{item_id}",
    }
    base.update(extra)
    return base


class CanalFalso:
    def __init__(self, nome="telegram", falhar=False):
        self.nome, self.falhar, self.enviadas = nome, falhar, []

    def enviar(self, dados):
        if self.falhar:
            raise RuntimeError("fora do ar")
        self.enviadas.append(dados)


@pytest.fixture
def config_robo(monkeypatch, db_session):
    db_session.add(User(email="robo@exemplo.com", nome="Robô", hashed_password="x"))
    db_session.commit()
    monkeypatch.setattr(settings, "ROBO_USUARIO_EMAIL", "robo@exemplo.com")
    monkeypatch.setattr(settings, "ROBO_PALAVRAS_CHAVE", ["fone"])
    monkeypatch.setattr(settings, "ROBO_FONTES", ["mercadolivre"])
    monkeypatch.setattr(settings, "ROBO_MODO", "automatico")
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_HORA", 6)
    monkeypatch.setattr(settings, "ROBO_PONTUACAO_MINIMA", 75)
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_DIA", 1000)
    monkeypatch.setattr(settings, "ROBO_HORA_INICIO", 0)
    monkeypatch.setattr(settings, "ROBO_HORA_FIM", 23)
    return db_session


# ---------- filtro ----------

def test_filtro_aprova_oferta_boa(db_session):
    assert filtro.avaliar(db_session, oferta(), AGORA).aprovada


def test_filtro_rejeita_desconto_bom_demais(db_session):
    r = filtro.avaliar(db_session, oferta(preco=10, anterior=200), AGORA)
    assert not r.aprovada and r.motivo.startswith("preço suspeito")


def test_filtro_rejeita_dados_incompletos(db_session):
    r = filtro.avaliar(db_session, oferta(url_afiliado=None), AGORA)
    assert not r.aprovada and "url_afiliado" in r.motivo


def test_filtro_detecta_desconto_inflado_pelo_historico(db_session):
    # o produto sempre custou ~105; agora o vendedor diz que era 200 e está 100
    for dias in (3, 2, 1):
        db_session.add(HistoricoPreco(item_id="MLB1", fonte="ML", preco=105.0,
                                      visto_em=(AGORA - timedelta(days=dias)).replace(tzinfo=None)))
    db_session.commit()
    r = filtro.avaliar(db_session, oferta(), AGORA)
    assert not r.aprovada and r.motivo.startswith("desconto inflado")


def test_filtro_nao_repete_mesma_oferta(db_session):
    db_session.add(Publicacao(item_id="MLB1", canal="telegram", status="enviado", preco=100.0,
                              criado_em=(AGORA - timedelta(days=1)).replace(tzinfo=None)))
    db_session.commit()
    assert filtro.avaliar(db_session, oferta(), AGORA).motivo == "já publicada recentemente"
    # se o preço cair mais, pode publicar de novo
    assert filtro.avaliar(db_session, oferta(preco=85), AGORA).aprovada


# ---------- ciclo do robô ----------

def test_ciclo_publica_so_as_boas(config_robo):
    canal = CanalFalso()
    busca = lambda palavra, limite: [oferta("MLB1"), oferta("MLB2", preco=190, anterior=200)]
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": busca}, [canal], AGORA)
    assert rel["coletadas"] == 2 and rel["publicadas"] == 1
    assert [o["item_id"] for o in canal.enviadas] == ["MLB1"]
    # segundo ciclo não reenvia
    rel2 = robo.executar_ciclo(config_robo, {"mercadolivre": busca}, [canal],
                               AGORA + timedelta(minutes=30))
    assert rel2["publicadas"] == 0 and len(canal.enviadas) == 1


def test_ciclo_respeita_limite_por_hora(config_robo, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_HORA", 2)
    canal = CanalFalso()
    busca = lambda p, l: [oferta(f"MLB{i}") for i in range(5)]
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": busca}, [canal], AGORA)
    assert rel["publicadas"] == 2 and rel["rejeitadas"]["limite por hora"] == 3


def test_ciclo_um_canal_fora_nao_impede_o_outro(config_robo):
    ok, quebrado = CanalFalso("telegram"), CanalFalso("whatsapp", falhar=True)
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": lambda p, l: [oferta()]},
                              [quebrado, ok], AGORA)
    assert rel["publicadas"] == 1 and len(ok.enviadas) == 1
    assert any("whatsapp" in e for e in rel["erros"])


def test_ciclo_fonte_quebrada_nao_derruba(config_robo):
    def quebra(p, l):
        raise ValueError("API fora")
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": quebra}, [CanalFalso()], AGORA)
    assert rel["coletadas"] == 0 and rel["erros"]


def test_ciclo_simulacao_nao_envia(config_robo, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_MODO", "simulacao")
    canal = CanalFalso()
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": lambda p, l: [oferta()]}, [canal], AGORA)
    assert rel["publicadas"] == 1 and canal.enviadas == []


def test_ciclo_exige_usuario_configurado(db_session, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_USUARIO_EMAIL", None)
    with pytest.raises(RuntimeError):
        robo.executar_ciclo(db_session, {}, [], AGORA)


# ---------- integrações ----------

def test_shopee_assinatura_e_conversao(monkeypatch):
    monkeypatch.setattr(settings, "SHOPEE_APP_ID", "123")
    monkeypatch.setattr(settings, "SHOPEE_APP_SECRET", "seg")
    capturado = {}

    def falso(metodo, url, cabecalhos=None, corpo=None, timeout=15, corpo_bruto=None):
        capturado["auth"] = cabecalhos["Authorization"]
        return {"data": {"productOfferV2": {"nodes": [{
            "itemId": 9, "productName": "Air Fryer", "priceMin": "80", "priceDiscountRate": 20,
            "ratingStar": "4.8", "sales": 1500, "commissionRate": "0.07",
            "offerLink": "https://s.shopee.com.br/x", "imageUrl": "https://img"}]}}}

    monkeypatch.setattr(shopee.http, "requisitar_json", falso)
    monkeypatch.setattr(shopee, "PAUSA_SEGUNDOS", 0)
    [o] = shopee.buscar_ofertas("air fryer")
    assert capturado["auth"].startswith("SHA256 Credential=123, Timestamp=")
    assert o["preco_anterior"] == 100.0 and o["comissao"] == 7.0 and o["item_id"] == "SHP9"


def test_mensagem_telegram_escapa_html():
    texto = publicadores.montar_mensagem(
        {**oferta(produto="Cabo <USB> & Co"), "desconto": 50.0}, "html")
    assert "&lt;USB&gt; &amp;" in texto


def test_dominio_permitido():
    assert dominio_permitido("https://produto.mercadolivre.com.br/MLB-1")
    assert dominio_permitido("https://meli.la/abc")
    assert not dominio_permitido("https://mercadolivre.com.br.golpe.com/x")
    assert not dominio_permitido("file:///etc/passwd")


def test_secret_key_publica_nao_e_usada():
    assert settings.SECRET_KEY != "chave_secreta_padrao_desenvolvimento_troque_em_producao"
    assert len(settings.SECRET_KEY) >= 32


def test_cors_nao_aceita_qualquer_origem(client):
    res = client.options("/api/v1/auth/login", headers={
        "Origin": "https://site-malicioso.com", "Access-Control-Request-Method": "POST"})
    assert res.headers.get("access-control-allow-origin") != "https://site-malicioso.com"


# ---------- token do Mercado Livre ----------

def test_meli_renova_token_expirado_e_guarda_o_novo(monkeypatch, tmp_path):
    from src.services import meli_auth

    monkeypatch.setattr(settings, "MELI_CLIENT_ID", "app")
    monkeypatch.setattr(settings, "MELI_CLIENT_SECRET", "seg")
    monkeypatch.setattr(meli_auth, "ARQUIVO_TOKEN", tmp_path / "t.json")
    (tmp_path / "t.json").write_text('{"access_token":"velho","refresh_token":"R1","expira_em":0}')
    enviado = {}

    def falso(metodo, url, cabecalhos=None, corpo=None, timeout=15, corpo_bruto=None):
        enviado["corpo"] = corpo_bruto.decode()
        return {"access_token": "novo", "refresh_token": "R2", "expires_in": 21600}

    monkeypatch.setattr(meli_auth.http, "requisitar_json", falso)
    assert meli_auth.obter_access_token() == "novo"
    assert "refresh_token=R1" in enviado["corpo"]
    # o refresh token novo foi salvo e o access token válido é reaproveitado sem nova chamada
    monkeypatch.setattr(meli_auth.http, "requisitar_json", lambda *a, **k: 1 / 0)
    assert meli_auth.obter_access_token() == "novo"
    assert '"R2"' in (tmp_path / "t.json").read_text()


def test_meli_sem_oauth_usa_token_fixo_ou_nenhum(monkeypatch):
    from src.services import meli_auth

    monkeypatch.setattr(settings, "MELI_CLIENT_ID", None)
    monkeypatch.setattr(settings, "MELI_ACCESS_TOKEN", None)
    assert meli_auth.obter_access_token() is None


def test_shopee_tenta_de_novo_no_system_error(monkeypatch):
    monkeypatch.setattr(settings, "SHOPEE_APP_ID", "123")
    monkeypatch.setattr(settings, "SHOPEE_APP_SECRET", "seg")
    monkeypatch.setattr(shopee, "PAUSA_SEGUNDOS", 0)
    respostas = [
        {"errors": [{"message": "error [10000]: System Error"}]},
        {"data": {"productOfferV2": {"nodes": []}}},
    ]
    monkeypatch.setattr(shopee.http, "requisitar_json", lambda *a, **k: respostas.pop(0))
    assert shopee.buscar_ofertas("panela") == []
    assert respostas == []


# ---------- ritmo de publicação ----------

def test_nao_publica_fora_do_horario(config_robo, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_HORA_INICIO", 8)
    monkeypatch.setattr(settings, "ROBO_HORA_FIM", 22)
    madrugada = datetime(2026, 12, 19, 6, 0, tzinfo=timezone.utc)  # 03:00 em São Paulo
    canal = CanalFalso()
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": lambda p, l: [oferta()]}, [canal], madrugada)
    assert rel["publicadas"] == 0 and rel["rejeitadas"]["fora do horário"] == 1


def test_espalha_cota_diaria_ao_longo_do_dia(config_robo, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_HORA_INICIO", 8)
    monkeypatch.setattr(settings, "ROBO_HORA_FIM", 22)
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_DIA", 14)
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_HORA", 6)
    canal = CanalFalso()
    busca = lambda p, l: [oferta(f"MLB{i}") for i in range(10)]
    # 08:00 em São Paulo: só meia hora da janela liberada -> 1 post
    cedo = datetime(2026, 12, 19, 11, 0, tzinfo=timezone.utc)
    rel = robo.executar_ciclo(config_robo, {"mercadolivre": busca}, [canal], cedo)
    assert rel["publicadas"] == 1 and rel["rejeitadas"]["limite do dia"] == 9


def test_cota_diaria_nunca_passa_do_maximo(config_robo, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_HORA_INICIO", 0)
    monkeypatch.setattr(settings, "ROBO_HORA_FIM", 23)
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_DIA", 3)
    monkeypatch.setattr(settings, "ROBO_MAX_POSTS_POR_HORA", 100)
    canal = CanalFalso()
    noite = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)  # 22:00 em São Paulo
    busca = lambda p, l: [oferta(f"MLB{i}") for i in range(10)]
    robo.executar_ciclo(config_robo, {"mercadolivre": busca}, [canal], noite)
    assert len(canal.enviadas) == 3
