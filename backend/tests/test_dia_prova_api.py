"""Dia de prova (D-113): plano no Hoje nos dias antes, duração, balanço com a volta da prova."""
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import criar_app
from conftest import PERFIL, com_conta

sys.path.insert(0, str(Path(__file__).parents[2] / "core" / "tests"))
from fit_sintetico import gerar  # noqa: E402

HOJE = date(2027, 3, 15)


RELOGIO = [HOJE]


def _app():
    RELOGIO[0] = HOJE
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", relogio=lambda: RELOGIO[0])))
    perfil = {**PERFIL, "equipamento": {**PERFIL.get("equipamento", {}), "potenciometro": True}}
    aid = c.post("/atletas", json={"perfil": perfil, "consentimento_dados_saude": True}).json()["id"]
    c.put(f"/atletas/{aid}/ftp", json={"valor": 250, "confirmar": True})
    return c, aid


def test_plano_de_prova_aparece_antes_e_a_duracao_pode_mudar():
    c, aid = _app()
    d = HOJE + timedelta(days=3)
    assert c.post(f"/atletas/{aid}/provas", json={"nome": "CR de Sintra", "prioridade": "A", "data": d.isoformat(),
                                                  "disciplina": "contrarrelogio"}).status_code == 201
    p = c.get(f"/atletas/{aid}/hoje").json()["prova"]
    assert p["nome"] == "CR de Sintra" and p["dias"] == 3 and p["duracao_estimada"] is True
    r = c.put(f"/atletas/{aid}/provas/duracao", json={"nome": "CR de Sintra", "data": d.isoformat(), "duracao_h": 0.5})
    assert r.status_code == 200
    g = c.get(f"/atletas/{aid}/hoje").json()["prova"]
    assert g["duracao_estimada"] is False and g["guia"]["ritmo"]["tipo"] == "alvo"
    assert 240 <= g["guia"]["ritmo"]["alvo"] <= 255
    assert c.put(f"/atletas/{aid}/provas/duracao", json={"nome": "X", "data": d.isoformat(), "duracao_h": 1}).status_code == 404


def test_balanco_usa_a_volta_do_dia_e_a_licao_aparece_na_prova_seguinte():
    c, aid = _app()
    d = HOJE + timedelta(days=1)
    assert c.post(f"/atletas/{aid}/provas", json={"nome": "CR Tejo", "prioridade": "B", "data": d.isoformat(), "duracao_h": 0.5,
                                                  "disciplina": "contrarrelogio"}).status_code == 201
    RELOGIO[0] = HOJE + timedelta(days=2)
    pts = [(i, 300 if i < 900 else 230, 160, 90) for i in range(1800)]
    fit = gerar(pts, datetime.combine(d, time(10, 0), tzinfo=timezone.utc))
    assert c.post(f"/atletas/{aid}/atividades", files={"ficheiro": ("p.fit", fit)}).status_code == 201
    h = c.get(f"/atletas/{aid}/hoje").json()
    assert h["balanco_prova"] is not None, (h["data"], h.get("prova"))
    assert h["balanco_prova"]["nome"] == "CR Tejo"
    b = c.post(f"/atletas/{aid}/provas/balanco", json={"nome": "CR Tejo", "data": d.isoformat(), "sensacao": 3,
                                                       "problemas": ["comecei_forte"]}).json()
    assert b["pacing"] == "forte_demais" and b["licao"]
    assert c.get(f"/atletas/{aid}/hoje").json()["balanco_prova"] is None
    r = c.post(f"/atletas/{aid}/provas", json={"nome": "CR Douro", "prioridade": "A", "data": (HOJE + timedelta(days=7)).isoformat(),
                                           "disciplina": "contrarrelogio", "duracao_h": 0.5})
    assert r.status_code == 201, r.text
    assert c.get(f"/atletas/{aid}/hoje").json()["prova"]["licao_anterior"] == b["licao"]
    assert c.post(f"/atletas/{aid}/provas/balanco", json={"nome": "CR Tejo", "data": d.isoformat(), "sensacao": 9,
                                                          "problemas": []}).status_code == 422
