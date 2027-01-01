"""Sincronização com o Intervals.icu (D-074). O cliente HTTP é substituído por um falso:
estes testes não tocam na rede nem em dados reais."""
import gzip
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.intervals import ErroIntervals, e_ciclismo
from app.main import criar_app
from fit_sintetico import gerar

from conftest import PERFIL, com_conta

H1 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
H2 = datetime(2026, 12, 3, 18, 0, tzinfo=timezone.utc)


class IntervalsFalso:
    """Imita as três chamadas usadas: lista de atletas, lista de atividades e ficheiro original."""

    def __init__(self):
        self.ficheiros = {
            "i1": gerar([(i, 250, 160, 90) for i in range(3600)], inicio=H1),                 # 1 h ao FTP → carga 100
            "i2": gzip.compress(gerar([(i, 200, 150, 90) for i in range(1800)], inicio=H2)),  # vem comprimido
        }
        self.lista = [
            {"id": "i1", "type": "Ride", "source": "WAHOO", "start_date_local": "2026-12-01T09:00:00", "file_type": "fit"},
            {"id": "i2", "type": "VirtualRide", "source": "ZWIFT", "start_date_local": "2026-12-03T18:00:00", "file_type": "fit"},
            {"id": "i3", "type": "Run", "source": "GARMIN_CONNECT", "start_date_local": "2026-12-02T07:00:00", "file_type": "fit"},
            {"id": "i4", "type": "Ride", "source": "STRAVA", "start_date_local": "2026-12-04T10:00:00"},
        ]
        self.pedidos: list[tuple] = []
        self.falhar = False
        self.calendario: dict[str, dict] = {}     # partilhado pelos clientes criados por token

    def atletas(self):
        return [{"id": "i74116", "name": "Treinador"}, {"id": "i500", "name": "Atleta"}]

    def enviar_eventos(self, eventos):
        if getattr(self, "falhar_envio", False):
            raise ErroIntervals("Intervals.icu respondeu 503 ao escrever no calendário")
        for e in eventos:
            self.calendario[e["external_id"]] = e
        self.pedidos.append(("enviar", len(eventos)))

    def apagar_eventos(self, ids_externos):
        for x in ids_externos:
            self.calendario.pop(x, None)
        self.pedidos.append(("apagar", len(ids_externos)))

    # calendário pela chave do treinador (D-091): eventos com número, por atleta
    def listar_eventos(self, atleta_id, oldest, newest):
        if getattr(self, "recusar_calendario", False):
            raise ErroIntervals("Intervals.icu recusou o acesso (403): confirma a chave e a autorização do atleta")
        cal = getattr(self, "cal_treinador", {}).get(atleta_id, [])
        return [e for e in cal if oldest.isoformat() <= e["start_date_local"][:10] <= newest.isoformat()]

    def criar_eventos(self, atleta_id, eventos):
        self.cal_treinador = getattr(self, "cal_treinador", {})
        cal = self.cal_treinador.setdefault(atleta_id, [])
        for e in eventos:
            self.proximo_id = getattr(self, "proximo_id", 1000) + 1
            cal.append({**e, "id": self.proximo_id})
        self.pedidos.append(("criar", atleta_id, len(eventos)))

    def apagar_eventos_por_id(self, atleta_id, ids):
        self.cal_treinador = getattr(self, "cal_treinador", {})
        cal = self.cal_treinador.get(atleta_id, [])
        self.cal_treinador[atleta_id] = [e for e in cal if e["id"] not in set(ids)]
        self.pedidos.append(("apagar_ids", atleta_id, len(ids)))

    def atividades(self, atleta_id, oldest, newest):
        self.pedidos.append(("atividades", atleta_id, oldest, newest))
        if self.falhar:
            raise ErroIntervals("Intervals.icu recusou o pedido (401)")
        return self.lista

    def ficheiro(self, atividade_id):
        self.pedidos.append(("ficheiro", atividade_id))
        return self.ficheiros[atividade_id]

    def bem_estar(self, atleta_id, oldest, newest):
        self.pedidos.append(("bem_estar", atleta_id, oldest, newest))
        if getattr(self, "falhar_bem_estar", False):
            raise ErroIntervals("Intervals.icu respondeu 500")
        return getattr(self, "dias_bem_estar", [])

    def forma(self, atleta_id, dia):
        self.pedidos.append(("forma", atleta_id, dia))
        return {"ctl": 60.0, "atl": 70.0}

    def perfil(self, atleta_id):
        base = {"id": atleta_id, "name": "Rita Sousa", "sex": "F", "icu_date_of_birth": "1992-04-10",
                "icu_weight": 58.5, "icu_resting_hr": 47, "email": "nao-copiar@exemplo.pt", "city": "Braga",
                "sportSettings": [{"types": ["Run"], "ftp": None, "lthr": 175, "max_hr": 195},
                                  {"types": ["Ride", "VirtualRide"], "ftp": 215, "lthr": 165, "max_hr": 188}]}
        if atleta_id == "i600":      # perfil incompleto no Intervals
            base = {"id": "i600", "name": "Sem Dados", "sportSettings": []}
        return base


@pytest.fixture
def falso():
    return IntervalsFalso()


@pytest.fixture
def cli(falso):
    return com_conta(TestClient(criar_app("sqlite:///:memory:", intervals=falso)))


@pytest.fixture
def aid(cli):
    r = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True})
    return r.json()["id"]


def test_tipos_de_ciclismo():
    for t in ("Ride", "VirtualRide", "GravelRide", "MountainBikeRide", "EBikeRide"):
        assert e_ciclismo(t)
    for t in ("Run", "Swim", "WeightTraining", "Walk", None):
        assert not e_ciclismo(t)


def test_lista_atletas_do_treinador(cli):
    r = cli.get("/intervals/atletas")
    assert r.status_code == 200
    assert [a["id"] for a in r.json()] == ["i74116", "i500"]


def test_sincronizar_exige_ligacao(cli, aid):
    assert cli.post(f"/atletas/{aid}/intervals/sincronizar").status_code == 409


def test_ligar_valida_id(cli, aid):
    assert cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "abc"}).status_code == 422
    r = cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    assert r.status_code == 200
    assert cli.get(f"/atletas/{aid}").json()["intervals"]["atleta_intervals"] == "i500"


def test_sincroniza_so_ciclismo_com_ficheiro_e_sem_repetir(cli, falso, aid):
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    r = cli.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["importadas"] == 2
    assert {x["motivo"] for x in j["ignoradas"]} == {"nao_ciclismo", "strava"}
    assert ("ficheiro", "i3") not in falso.pedidos and ("ficheiro", "i4") not in falso.pedidos
    atvs = cli.get(f"/atletas/{aid}/exportar").json()["atividades"]
    assert len(atvs) == 2
    assert sorted(round(a["carga"]) for a in atvs) == [32, 100]       # 1 h a 250 W = 100; 30 min a 200 W: 0,5 h × 0,8² × 100 = 32
    # segunda sincronização: nada novo, nenhum ficheiro descarregado outra vez
    n = len([p for p in falso.pedidos if p[0] == "ficheiro"])
    j2 = cli.post(f"/atletas/{aid}/intervals/sincronizar").json()
    assert j2["importadas"] == 0
    assert len([p for p in falso.pedidos if p[0] == "ficheiro"]) == n
    assert cli.get(f"/atletas/{aid}").json()["intervals"]["ultima_sincronizacao"] is not None


def test_erro_do_intervals_vira_502(cli, falso, aid):
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    falso.falhar = True
    r = cli.post(f"/atletas/{aid}/intervals/sincronizar")
    assert r.status_code == 502
    assert "401" in r.json()["detail"]


def test_sincronizar_todos(cli, falso, aid):
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    outro = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]   # sem ligação
    r = cli.post("/intervals/sincronizar")
    assert r.status_code == 200
    assert r.json() == {str(aid): {"importadas": 2, "erro": None, "strava": 1}}
    assert outro not in [int(k) for k in r.json()]


def test_desligar_mantem_atividades(cli, aid):
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    cli.post(f"/atletas/{aid}/intervals/sincronizar")
    assert cli.delete(f"/atletas/{aid}/intervals").status_code == 204
    assert cli.get(f"/atletas/{aid}").json()["intervals"] is None
    assert len(cli.get(f"/atletas/{aid}/exportar").json()["atividades"]) == 2


def test_sincronizacao_automatica_usa_a_mesma_rotina(falso):
    app = criar_app("sqlite:///:memory:", intervals=falso, sinc_auto=False)
    c = com_conta(TestClient(app))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    c.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    assert app.state.sincronizar_agora() == {str(aid): {"importadas": 2, "erro": None, "strava": 1}}
    assert app.state.sincronizar_agora() == {str(aid): {"importadas": 0, "erro": None, "strava": 1}}


# ------------------------------------------------------------ área do treinador

def test_adicionar_atleta_do_intervals_preenche_o_perfil(cli, falso):
    corpo = {"consentimento_confirmado": True, "nivel": "intermedio", "disciplina": "estrada"}
    r = cli.post("/intervals/atletas/i500/adicionar", json=corpo)
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["sincronizacao"]["importadas"] == 2
    p = cli.get(f"/atletas/{j['id']}").json()
    assert p["intervals"]["atleta_intervals"] == "i500"
    perf = p["perfil"]
    assert (perf["nome"], perf["sexo"], perf["data_nascimento"], perf["peso_kg"]) == ("Rita Sousa", "F", "1992-04-10", 58.5)
    assert (perf["ftp"]["valor"], perf["fc_limiar"]["valor"], perf["fc_max"]["valor"], perf["fc_repouso"]["valor"]) == (215, 165, 188, 47)
    assert "nao-copiar" not in str(cli.get(f"/atletas/{j['id']}/exportar").json())       # minimização: nada de email/cidade
    # não se adiciona duas vezes o mesmo atleta
    assert cli.post("/intervals/atletas/i500/adicionar", json=corpo).status_code == 409


def test_adicionar_exige_consentimento(cli):
    r = cli.post("/intervals/atletas/i500/adicionar", json={"consentimento_confirmado": False, "nivel": "intermedio", "disciplina": "estrada"})
    assert r.status_code == 400


def test_adicionar_diz_o_que_falta(cli):
    corpo = {"consentimento_confirmado": True, "nivel": "iniciante", "disciplina": "estrada"}
    r = cli.post("/intervals/atletas/i600/adicionar", json=corpo)
    assert r.status_code == 422
    assert set(r.json()["detail"]["faltam"]) == {"data_nascimento", "sexo", "peso_kg"}
    r = cli.post("/intervals/atletas/i600/adicionar", json={**corpo, "data_nascimento": "2000-01-01", "sexo": "M", "peso_kg": 70})
    assert r.status_code == 201, r.text


def test_painel_do_treinador(cli, falso):
    corpo = {"consentimento_confirmado": True, "nivel": "intermedio", "disciplina": "estrada"}
    aid = cli.post("/intervals/atletas/i500/adicionar", json=corpo).json()["id"]
    demo = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    r = cli.get("/treinador/atletas", params={"data": "2026-12-04"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["aviso"] is None
    por = {(x["intervals_id"], x["wattwise_id"]): x for x in j["atletas"]}
    rita = por[("i500", aid)]
    assert rita["estado"] in ("verde", "amarelo", "vermelho", "bloqueado")
    assert rita["ultima_volta"] == "2026-12-03"
    assert rita["vfc"] == "sem"                                 # o falso não tem bem-estar
    assert round(rita["carga_7d"]) == 178            # FTP dela 215 W: 1 h a 250 W = 135; 30 min a 200 W = 43
    assert por[("i74116", None)]["estado"] is None                # está no Intervals, ainda não na Wattwise
    assert por[(None, demo)]["nome"] == "Atleta de Teste"         # está na Wattwise, sem Intervals


def test_painel_funciona_sem_intervals(cli, falso):
    cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True})
    falso.atletas = lambda: (_ for _ in ()).throw(ErroIntervals("sem ligação ao Intervals.icu"))
    j = cli.get("/treinador/atletas").json()
    assert "Intervals" in j["aviso"]
    assert len(j["atletas"]) == 1


def test_primeira_ligacao_comeca_com_a_condicao_do_intervals(falso):
    """Sem isto a Condição começaria em 0 há 90 dias e ficaria muito abaixo da real (D-075)."""
    from datetime import date
    cli = com_conta(TestClient(criar_app("sqlite:///:memory:", intervals=falso, relogio=lambda: date(2026, 12, 5))))
    aid = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    cli.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30})
    pedidos_forma = [p for p in falso.pedidos if p[0] == "forma"]
    assert pedidos_forma == [("forma", "i500", date(2026, 11, 4))]       # véspera do 1.º dia importado (5/12 − 30 dias)
    h = cli.get(f"/atletas/{aid}/hoje", params={"data": "2026-12-04"}).json()
    # partindo de 60 a 4/11, com só 2 voltas em 30 dias desce para ~33; a partir de 0 daria ~3
    assert 30 < h["condicao"] < 36
    # segunda sincronização não volta a pedir a forma inicial
    cli.post(f"/atletas/{aid}/intervals/sincronizar")
    assert len([p for p in falso.pedidos if p[0] == "forma"]) == 1


# ------------------------------------------------------------ VFC, FC de repouso e sono (D-076)

def _bem(dia, hrv=None, fcr=None, sono_s=None, **outros):
    return {"id": dia, "hrv": hrv, "restingHR": fcr, "sleepSecs": sono_s, "ctl": 50.0, "atl": 50.0, **outros}


def test_medicoes_do_dia_inclui_fc_media_durante_o_sono():
    from app.intervals import medicoes_do_dia
    assert medicoes_do_dia({"avgSleepingHR": 54.6, "restingHR": 47}) == {"fc_repouso": 47, "fc_sono": 54.6}
    assert "fc_sono" not in medicoes_do_dia({"avgSleepingHR": None, "hrv": 60})


def _app_fixa(falso, dia):
    from datetime import date
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", intervals=falso, relogio=lambda: date.fromisoformat(dia))))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    c.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    return c, aid


def test_importa_so_medicoes_vfc_fc_repouso_e_sono(falso):
    falso.dias_bem_estar = [_bem("2026-12-03", hrv=62.5, fcr=48, sono_s=7 * 3600 + 1800, soreness=3, mood=2),
                            _bem("2026-12-04")]                       # dia sem medições: não cria nada
    c, aid = _app_fixa(falso, "2026-12-05")
    j = c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30}).json()
    assert j["dias_bem_estar"] == 1
    be = c.get(f"/atletas/{aid}/exportar").json()["bem_estar"]
    assert be == [{"data": "2026-12-03", "rmssd": 62.5, "fonte_vfc": "intervals", "fc_repouso": 48, "sono_h": 7.5,
                   "dores": 4, "humor": 4,
                   "origem": {"rmssd": "intervals", "fc_repouso": "intervals", "sono_h": "intervals",
                              "dores": "intervals", "humor": "intervals"}}]
    # D-112: as sensações do Intervals (1–4, 1 = melhor) entram já na escala 1–5 da Wattwise


def test_questionario_da_manha_nao_apaga_o_que_veio_do_intervals(falso):
    falso.dias_bem_estar = [_bem("2026-12-05", hrv=62.5, fcr=48, sono_s=8 * 3600)]
    c, aid = _app_fixa(falso, "2026-12-05")
    c.post(f"/atletas/{aid}/intervals/sincronizar")
    c.post(f"/atletas/{aid}/manha", json={"data": "2026-12-05", "cansaco": 4, "sono_h": 6})   # o atleta corrige o sono
    d = c.get(f"/atletas/{aid}/exportar").json()["bem_estar"][0]
    assert (d["rmssd"], d["fc_repouso"], d["cansaco"], d["sono_h"]) == (62.5, 48, 4, 6)
    assert d["origem"] == {"rmssd": "intervals", "fc_repouso": "intervals"}           # o sono passou a ser do atleta
    # nova sincronização não sobrepõe o que o atleta escreveu
    c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 3})
    assert c.get(f"/atletas/{aid}/exportar").json()["bem_estar"][0]["sono_h"] == 6


def test_vfc_do_intervals_entra_na_decisao_do_dia(falso):
    from datetime import date, timedelta
    d0 = date(2026, 11, 1)
    # 30 noites normais e depois 5 noites seguidas com VFC baixa (uma noite má sozinha não chega: média de 7 dias, D-026)
    dias = [_bem((d0 + timedelta(days=k)).isoformat(), hrv=(60 + k % 3) if k < 30 else 40, fcr=48, sono_s=8 * 3600)
            for k in range(35)]
    falso.dias_bem_estar = dias
    c, aid = _app_fixa(falso, "2026-12-05")
    c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 40})
    h = c.get(f"/atletas/{aid}/hoje").json()
    assert "vfc" not in h["dados_em_falta"]
    assert any(x["codigo"] == "vfc_abaixo" for x in h["sinais"]), h["sinais"]


def test_falha_no_bem_estar_nao_impede_as_voltas(falso):
    falso.falhar_bem_estar = True
    c, aid = _app_fixa(falso, "2026-12-05")
    j = c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30}).json()
    assert j["importadas"] == 2
    assert "500" in j["aviso_bem_estar"]


def test_listas_de_voltas_nao_carregam_os_ficheiros_fit(cli, falso):
    """D-094: o FIT original só se lê quando é pedido; carregá-lo em todas as listas esgotou a memória."""
    from sqlalchemy import inspect as sa_inspect
    from app.db import AtividadeDB
    assert "ficheiro" in sa_inspect(AtividadeDB).mapper.attrs and \
        sa_inspect(AtividadeDB).mapper.attrs["ficheiro"].deferred
    r = cli.post("/intervals/atletas/i500/adicionar", json={"consentimento_confirmado": True, "nivel": "intermedio", "disciplina": "estrada"})
    assert r.json()["sincronizacao"]["importadas"] == 2


def test_ligar_perfil_existente_ao_intervals(cli, falso, aid):
    """O atleta criou conta sozinho; o treinador liga esse perfil ao atleta que o segue no Intervals."""
    r = cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    assert r.status_code == 200, r.text
    assert cli.post(f"/atletas/{aid}/intervals/sincronizar").json()["importadas"] == 2
    # o mesmo atleta do Intervals não fica ligado a dois perfis
    from conftest import PERFIL
    outro = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    assert cli.put(f"/atletas/{outro}/intervals", json={"atleta_intervals": "i500"}).status_code == 409
