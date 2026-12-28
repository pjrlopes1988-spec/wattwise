"""Ecrã Progresso: dados reais do atleta (D-089)."""
from datetime import datetime, timedelta, timezone

from fit_sintetico import gerar


def _volta(cliente, atleta, dias_atras: int, watts: float, segundos: int = 1800):
    inicio = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0) - timedelta(days=dias_atras)
    fit = gerar([(i, watts, 150, 90) for i in range(segundos)], inicio=inicio)
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("a.fit", fit)})
    assert r.status_code == 201, r.text


def test_progresso_sem_voltas(cliente, atleta):
    r = cliente.get(f"/atletas/{atleta}/progresso")
    assert r.status_code == 200, r.text
    p = r.json()
    assert len(p["semanas"]) == 12 and all(s["voltas"] == 0 for s in p["semanas"])
    assert p["forma"]["agora"] is None and p["recordes"] == []
    assert [c["duracao_s"] for c in p["curva"]] == [5, 15, 60, 300, 1200, 1800]
    assert p["zonas"]["voltas"] == 0 and set(p["bem_estar"]) == {"rmssd", "fc_repouso", "fc_sono", "sono_h"}


def test_progresso_com_voltas_e_bem_estar(cliente, atleta):
    _volta(cliente, atleta, 40, 230)
    _volta(cliente, atleta, 2, 260)
    cliente.post(f"/atletas/{atleta}/manha", json={"cansaco": 2, "dores": 1, "stress": 2, "humor": 4, "sono_h": 7.5, "rmssd": 62})
    p = cliente.get(f"/atletas/{atleta}/progresso").json()
    assert sum(s["voltas"] for s in p["semanas"]) == 2 and p["semanas"][-1]["inicio"] <= p["hoje"]
    c20 = next(c for c in p["curva"] if c["duracao_s"] == 1200)
    assert round(c20["atual"]) == 260
    assert [(r["duracao_s"], round(r["potencia"]), round(r["anterior"])) for r in p["recordes"]][:1] == [(5, 260, 230)]
    f = p["forma"]
    assert f["agora"]["condicao"] > 0 and f["agora"]["faixa"] in ("a_calibrar", "transicao", "fresco", "neutra", "otima", "risco")
    assert f["agora"]["frescura"] == round(f["agora"]["condicao"] - f["agora"]["fadiga"], 1)   # mesmo momento
    assert len(f["dias"]) >= 40 and f["dias"][-1]["data"] == p["hoje"]
    assert p["zonas"]["voltas"] == 1 and sum(p["zonas"]["segundos"]) > 0     # só a volta dos últimos 28 dias
    assert p["bem_estar"]["sono_h"]["media_7d"] == 7.5 and p["bem_estar"]["rmssd"]["serie"][-1][1] == 62
    assert p["peso_kg"] > 0


def test_progresso_so_do_proprio(cliente, atleta):
    from fastapi.testclient import TestClient
    assert TestClient(cliente.app).get(f"/atletas/{atleta}/progresso").status_code == 401
