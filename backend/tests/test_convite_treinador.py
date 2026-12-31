"""Convite por atleta e treinos no calendário pela chave do treinador (D-091)."""
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.main import criar_app
from conftest import com_conta
from test_intervals import IntervalsFalso

CORPO = {"consentimento_confirmado": True, "nivel": "intermedio", "disciplina": "estrada"}


@pytest.fixture
def falso():
    return IntervalsFalso()


@pytest.fixture
def cli(falso):
    return com_conta(TestClient(criar_app("sqlite:///:memory:", intervals=falso)))


@pytest.fixture
def aid(cli):
    r = cli.post("/intervals/atletas/i500/adicionar", json=CORPO)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _codigo(cli, aid):
    r = cli.post(f"/treinador/atletas/{aid}/convite")
    assert r.status_code == 201, r.text
    return parse_qs(urlparse(r.json()["url"]).query)["convite"][0]


# ------------------------------------------------------------ convite
def test_convite_cria_a_conta_do_atleta_ligada_ao_perfil(cli, aid):
    codigo = _codigo(cli, aid)
    novo = TestClient(cli.app)
    v = novo.get(f"/convites/{codigo}")
    assert v.status_code == 200 and v.json() == {"nome": "Rita"}          # só o primeiro nome
    r = novo.post(f"/convites/{codigo}/aceitar", json={"email": "Rita@Exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": True})
    assert r.status_code == 201, r.text
    novo.headers["Authorization"] = f"Bearer {r.json()['token']}"
    eu = novo.get("/eu").json()
    assert eu["atleta_id"] == aid and eu["admin"] is False and eu["email"] == "rita@exemplo.pt"
    assert novo.get(f"/atletas/{aid}/progresso").status_code == 200
    # a conta é permanente: entra com email e palavra-passe, sem convite
    assert TestClient(cli.app).post("/sessoes", json={"email": "rita@exemplo.pt", "senha": "palavra-passe-1"}).status_code == 200


def test_convite_so_serve_uma_vez(cli, aid):
    codigo = _codigo(cli, aid)
    c = TestClient(cli.app)
    assert c.post(f"/convites/{codigo}/aceitar", json={"email": "a@exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": True}).status_code == 201
    assert c.get(f"/convites/{codigo}").status_code == 404
    assert c.post(f"/convites/{codigo}/aceitar", json={"email": "b@exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": True}).status_code == 404
    assert cli.post(f"/treinador/atletas/{aid}/convite").status_code == 409            # já tem conta


def test_convite_exige_consentimento_e_codigo_valido(cli, aid):
    codigo = _codigo(cli, aid)
    c = TestClient(cli.app)
    assert c.post(f"/convites/{codigo}/aceitar", json={"email": "a@exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": False}).status_code == 400
    assert c.get("/convites/inventado").status_code == 404
    assert c.get(f"/convites/{codigo}").status_code == 200                              # recusar não gasta o convite


def test_novo_convite_anula_o_anterior(cli, aid):
    velho = _codigo(cli, aid)
    novo = _codigo(cli, aid)
    c = TestClient(cli.app)
    assert c.get(f"/convites/{velho}").status_code == 404 and c.get(f"/convites/{novo}").status_code == 200


def test_convite_expira():
    agora = [date(2026, 12, 29)]
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", intervals=IntervalsFalso(), relogio=lambda: agora[0])))
    aid = c.post("/intervals/atletas/i500/adicionar", json=CORPO).json()["id"]
    codigo = _codigo(c, aid)
    agora[0] += timedelta(days=8)
    assert TestClient(c.app).get(f"/convites/{codigo}").status_code == 404


def test_so_o_administrador_convida(cli, aid):
    codigo = _codigo(cli, aid)
    atleta = TestClient(cli.app)
    tok = atleta.post(f"/convites/{codigo}/aceitar", json={"email": "a@exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": True}).json()["token"]
    atleta.headers["Authorization"] = f"Bearer {tok}"
    assert atleta.post(f"/treinador/atletas/{aid}/convite").status_code == 403


# ------------------------------------------------------------ calendário pela chave do treinador
def test_calendario_pela_chave_do_treinador_so_mexe_nos_eventos_da_wattwise(cli, aid, falso):
    hoje = date.today()
    falso.cal_treinador = {"i500": [{"id": 1, "start_date_local": f"{hoje.isoformat()}T00:00:00", "name": "Nota do treinador",
                                     "category": "NOTE"}]}
    r = cli.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": True})
    assert r.status_code == 200, r.text
    assert r.json()["envia_treinos"] is True and r.json()["erro_envio"] is None and r.json()["modo_envio"] == "treinador"
    cal = falso.cal_treinador["i500"]
    nossos = [e for e in cal if str(e.get("external_id", "")).startswith("wattwise-")]
    assert nossos and any(e["name"] == "Nota do treinador" for e in cal)
    # segundo envio forçado: substitui os nossos, não duplica, e a nota fica
    n = len(nossos)
    cli.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": True})
    cal = falso.cal_treinador["i500"]
    assert len([e for e in cal if str(e.get("external_id", "")).startswith("wattwise-")]) == n
    assert any(e["name"] == "Nota do treinador" for e in cal)
    # desligar: tira os nossos e deixa a nota
    r = cli.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": False})
    assert r.json()["envia_treinos"] is False
    assert [e["name"] for e in falso.cal_treinador["i500"]] == ["Nota do treinador"]


def test_calendario_recusado_fica_registado(cli, aid, falso):
    falso.recusar_calendario = True
    r = cli.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": True})
    assert r.status_code == 200 and r.json()["erro_envio"]


def test_calendario_so_para_atletas_ligados_ao_intervals(cli):
    from conftest import PERFIL
    sem = cli.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    assert cli.put(f"/treinador/atletas/{sem}/calendario", json={"ativo": True}).status_code == 409


def test_painel_mostra_conta_e_calendario(cli, aid):
    linha = next(a for a in cli.get("/treinador/atletas").json()["atletas"] if a["wattwise_id"] == aid)
    assert linha["tem_conta"] is False and linha["calendario_treinador"] is False
    cli.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": True})
    linha = next(a for a in cli.get("/treinador/atletas").json()["atletas"] if a["wattwise_id"] == aid)
    assert linha["calendario_treinador"] is True and linha["ultimo_envio"]


# ------------------------------------------------------------ o treinador também é atleta
def test_treinador_liga_a_propria_conta_ao_perfil(cli, aid):
    _codigo(cli, aid)
    r = cli.post(f"/treinador/atletas/{aid}/sou_eu")
    assert r.status_code == 200, r.text
    eu = cli.get("/eu").json()
    assert eu["atleta_id"] == aid and eu["admin"] is True
    linha = next(a for a in cli.get("/treinador/atletas").json()["atletas"] if a["wattwise_id"] == aid)
    assert linha["tem_conta"] is True
    assert cli.post(f"/treinador/atletas/{aid}/convite").status_code == 409      # já tem conta: a tua


def test_sou_eu_nao_rouba_o_perfil_de_outro(cli, aid):
    codigo = _codigo(cli, aid)
    TestClient(cli.app).post(f"/convites/{codigo}/aceitar", json={"email": "a@exemplo.pt", "senha": "palavra-passe-1", "consentimento_dados_saude": True})
    assert cli.post(f"/treinador/atletas/{aid}/sou_eu").status_code == 409


# ------------------------------------------------------------ passagem da chave do treinador para OAuth
def test_ao_ligar_por_oauth_retira_os_treinos_postos_pela_chave_do_treinador():
    from datetime import date
    from test_intervals_calendario import OauthCal
    from test_intervals_oauth import CHAVE, atleta_com_conta, ligar
    o, coach = OauthCal(), IntervalsFalso()
    hoje = date.today().isoformat()
    coach.cal_treinador = {"i500": [{"id": 1, "start_date_local": f"{hoje}T00:00:00", "name": "Nota do treinador", "category": "NOTE"}]}
    c = TestClient(criar_app("sqlite:///:memory:", admins=("ana@exemplo.pt",), inscricao_aberta=True, intervals=coach,
                             trocar_codigo_oauth=o.trocar, fabrica_intervals=o.fabrica, intervals_oauth_cliente="cliente-wattwise",
                             chave_cifra=CHAVE, url_site="https://wattwise.exemplo"), follow_redirects=False)
    h, aid = atleta_com_conta(c)
    c.put(f"/atletas/{aid}/intervals", json={"atleta_intervals": "i500"}, headers=h)
    c.put(f"/treinador/atletas/{aid}/calendario", json={"ativo": True}, headers=h)
    assert len(coach.cal_treinador["i500"]) > 1                       # treinos postos pela chave
    _, _, r = ligar(c, h)
    assert r.status_code in (302, 303, 307)
    assert [e["name"] for e in coach.cal_treinador["i500"]] == ["Nota do treinador"]   # só os da Wattwise saem
    assert o.fonte.calendario                                          # e agora vão pela ligação do atleta
    linha = next(a for a in c.get("/treinador/atletas", headers=h).json()["atletas"] if a["wattwise_id"] == aid)
    assert linha["calendario_treinador"] is False
    assert c.get(f"/atletas/{aid}", headers=h).json()["intervals"]["modo_envio"] == "atleta"
