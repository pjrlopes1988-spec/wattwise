"""Sincronização com o Intervals.icu (D-074). O cliente HTTP é substituído por um falso:
estes testes não tocam na rede nem em dados reais."""
import gzip
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.intervals import ErroIntervals, e_ciclismo
from app.main import criar_app
from fit_sintetico import gerar

from conftest import PERFIL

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

    def atletas(self):
        return [{"id": "i74116", "name": "Treinador"}, {"id": "i500", "name": "Atleta"}]

    def atividades(self, atleta_id, oldest, newest):
        self.pedidos.append(("atividades", atleta_id, oldest, newest))
        if self.falhar:
            raise ErroIntervals("Intervals.icu recusou o pedido (401)")
        return self.lista

    def ficheiro(self, atividade_id):
        self.pedidos.append(("ficheiro", atividade_id))
        return self.ficheiros[atividade_id]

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
    return TestClient(criar_app("sqlite:///:memory:", intervals=falso))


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
    assert r.json() == {str(aid): {"importadas": 2, "erro": None}}
    assert outro not in [int(k) for k in r.json()]


def test_desligar_mantem_atividades(cli, aid):
    cli.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    cli.post(f"/atletas/{aid}/intervals/sincronizar")
    assert cli.delete(f"/atletas/{aid}/intervals").status_code == 204
    assert cli.get(f"/atletas/{aid}").json()["intervals"] is None
    assert len(cli.get(f"/atletas/{aid}/exportar").json()["atividades"]) == 2


def test_sincronizacao_automatica_usa_a_mesma_rotina(falso):
    app = criar_app("sqlite:///:memory:", intervals=falso, sinc_auto=False)
    c = TestClient(app)
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    c.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"})
    assert app.state.sincronizar_agora() == {str(aid): {"importadas": 2, "erro": None}}
    assert app.state.sincronizar_agora() == {str(aid): {"importadas": 0, "erro": None}}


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
    cli = TestClient(criar_app("sqlite:///:memory:", intervals=falso, relogio=lambda: date(2026, 12, 5)))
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
