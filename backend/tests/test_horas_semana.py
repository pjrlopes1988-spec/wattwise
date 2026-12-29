"""Horas de treino por semana no perfil (D-092)."""
from fastapi.testclient import TestClient

from app.main import criar_app
from conftest import PERFIL, com_conta


def _cli():
    c = com_conta(TestClient(criar_app("sqlite:///:memory:")))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    return c, aid


def test_horas_por_semana_definem_os_minutos_de_cada_dia():
    c, aid = _cli()
    r = c.put(f"/atletas/{aid}/preferencias", json={"horas_semana": 8, "dias": [1, 3, 5, 6], "dia_longo": 6})
    assert r.status_code == 200, r.text
    j = c.get(f"/atletas/{aid}").json()
    assert j["horas_semana"] == 8 and j["perfil"]["dia_longo"] == 6
    disp = j["perfil"]["disponibilidade"]
    assert sum(disp) == 480 and disp[0] == disp[2] == disp[4] == 0 and disp[6] == max(disp)
    # o plano da semana respeita os dias escolhidos
    plano = c.get(f"/atletas/{aid}/plano").json()
    from datetime import date
    treinos = [t for sem in plano["semanas"] for t in sem["treinos"] if t.get("papel") != "prova"]
    assert treinos and all(date.fromisoformat(t["data"]).weekday() in (1, 3, 5, 6) for t in treinos)


def test_horas_impossiveis_sao_recusadas():
    c, aid = _cli()
    assert c.put(f"/atletas/{aid}/preferencias", json={"horas_semana": 2, "dias": [0, 1, 2, 3, 4, 5, 6], "dia_longo": 6}).status_code == 422
    assert c.put(f"/atletas/{aid}/preferencias", json={"horas_semana": 8, "dias": [0, 1], "dia_longo": 6}).status_code == 422


def test_mudar_o_ftp_nao_apaga_as_horas_por_semana():
    c, aid = _cli()
    c.put(f"/atletas/{aid}/preferencias", json={"horas_semana": 8, "dias": [1, 3, 5, 6], "dia_longo": 6})
    r = c.put(f"/atletas/{aid}/ftp", json={"valor": 250, "confirmar": True})
    assert r.status_code == 200 and r.json()["guardado"], r.text
    assert c.get(f"/atletas/{aid}").json()["horas_semana"] == 8
