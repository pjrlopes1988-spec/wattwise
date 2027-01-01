"""'Como correu?' e dificuldade que se ajusta (D-103)."""
from datetime import date, datetime, time, timedelta, timezone

from fit_sintetico import gerar


def _treino_do_tipo(cliente, tipo):
    return next(x for x in cliente.get("/treinos", params={"tipo": tipo, "ambiente": "indoor"}).json()
                if sum(1 for p in x["passos"] if p["pct_min"] >= 76) >= 2)


def _volta(cliente, atleta, t, d, fator=1.0):
    pts, s = [], 0
    for p in t["passos"]:
        w = (p["pct_min"] + p["pct_max"]) / 200 * 250 * (fator if p["pct_min"] >= 76 else 1)
        pts += [(s + i, w, 140, 88) for i in range(p["segundos"])]
        s += p["segundos"]
    inicio = datetime.combine(d, time(7, 0), tzinfo=timezone.utc)
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("v.fit", gerar(pts, inicio))})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _app_com_relogio():
    from fastapi.testclient import TestClient
    from app.main import criar_app
    from conftest import PERFIL, com_conta
    dia = [date.today()]
    c = com_conta(TestClient(criar_app("sqlite:///:memory:", relogio=lambda: dia[0])))
    aid = c.post("/atletas", json={"perfil": PERFIL, "consentimento_dados_saude": True}).json()["id"]
    return c, aid, dia


def _dia(cliente, atleta, t, dia, d, fator, rpe):
    dia[0] = d
    cliente.get(f"/atletas/{atleta}/hoje")
    assert cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": t["id"]}).status_code == 200
    vid = _volta(cliente, atleta, t, d, fator)
    r = cliente.put(f"/atletas/{atleta}/atividades/{vid}/sensacao", json={"rpe": rpe})
    assert r.status_code == 200, r.text
    return r.json()


def test_sensacao_valida_e_fica_na_volta(cliente, atleta):
    t = _treino_do_tipo(cliente, "sweetspot")
    d = date.today()
    cliente.get(f"/atletas/{atleta}/hoje")
    cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": t["id"]})
    vid = _volta(cliente, atleta, t, d)
    assert cliente.put(f"/atletas/{atleta}/atividades/{vid}/sensacao", json={"rpe": 11}).status_code == 422
    r = cliente.put(f"/atletas/{atleta}/atividades/{vid}/sensacao", json={"rpe": 4}).json()
    assert r["avaliacao"]["resultado"] == "facil" and r["avaliacao"]["tipo"] == "sweetspot"
    h = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert h["feitas"][0]["rpe"] == 4 and h["avaliacao"]["resultado"] == "facil"


def test_duas_sessoes_falhadas_baixam_o_nivel_do_tipo():
    c, aid, dia = _app_com_relogio()
    t = _treino_do_tipo(c, "vo2max")
    d0 = dia[0]
    _dia(c, aid, t, dia, d0, 0.8, 9)
    r = _dia(c, aid, t, dia, d0 + timedelta(days=2), 0.8, 9)
    assert r["avaliacao"]["resultado"] == "falhou" and r["evento"]["delta"] == -1
    assert c.get(f"/atletas/{aid}/hoje").json()["evento"]["tipo"] == "vo2max"      # o Hoje avisa
    n = c.get(f"/atletas/{aid}/niveis").json()
    assert n["ajustes"]["vo2max"] == -1 and n["eventos"][-1]["tipo"] == "vo2max"


def test_a_avaliacao_so_muda_o_plano_a_partir_do_dia_seguinte():
    c, aid, dia = _app_com_relogio()
    p0 = c.get(f"/atletas/{aid}/plano").json()
    tipos = [x["opcoes"][0]["tipo"] for s_ in p0["semanas"] for x in s_["treinos"] if x["papel"] == "sessao_chave"]
    tipo = next(x for x in ("sweetspot", "limiar", "tempo", "vo2max") if x in tipos)
    t = _treino_do_tipo(c, tipo)
    d0 = dia[0]
    _dia(c, aid, t, dia, d0, 0.8, 9)
    plano_antes = c.get(f"/atletas/{aid}/plano").json()
    _dia(c, aid, t, dia, d0 + timedelta(days=2), 0.8, 9)
    assert c.get(f"/atletas/{aid}/execucao").json()["treino"] == t["nome"]        # hoje compara com o que fez
    ids = lambda p: [x["opcoes"][0]["id"] for s_ in p["semanas"] for x in s_["treinos"] if x["data"] > dia[0].isoformat()]  # noqa: E731
    assert ids(c.get(f"/atletas/{aid}/plano").json()) == ids(plano_antes)           # hoje ainda não muda o plano
    dia[0] = d0 + timedelta(days=3)                                                  # amanhã: o ajuste já entra
    assert c.get(f"/atletas/{aid}/niveis").json()["ajustes"] == {tipo: -1}
    assert ids(c.get(f"/atletas/{aid}/plano").json()) != ids(plano_antes)
