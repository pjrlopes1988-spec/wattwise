"""Intervalo a intervalo no Hoje e resumo dos últimos dias no painel do treinador (D-101)."""
from datetime import date, datetime, time, timezone

from fit_sintetico import gerar


def _enviar(cliente, atleta, blocos):
    pts, t = [], 0
    for s, w in blocos:
        pts += [(t + i, w, 140, 88) for i in range(s)]
        t += s
    inicio = datetime.combine(date.today(), time(7, 0), tzinfo=timezone.utc)
    r = cliente.post(f"/atletas/{atleta}/atividades", files={"ficheiro": ("v.fit", gerar(pts, inicio))})
    assert r.status_code == 201, r.text


def _trocar_para(cliente, atleta, tid):
    assert cliente.post(f"/atletas/{atleta}/hoje/trocar", json={"treino_id": tid}).status_code == 200


def test_execucao_intervalo_a_intervalo(cliente, atleta):
    cliente.get(f"/atletas/{atleta}/hoje")
    t = next(x for x in cliente.get("/treinos", params={"tipo": "sweetspot", "ambiente": "indoor"}).json()
             if sum(1 for p in x["passos"] if p["pct_min"] >= 76) == 2)
    _trocar_para(cliente, atleta, t["id"])
    j = cliente.get(f"/atletas/{atleta}/hoje").json()
    assert cliente.get(f"/atletas/{atleta}/execucao").json()["intervalos"] == []          # ainda sem volta
    ftp = 250
    trab = [p for p in t["passos"] if p["pct_min"] >= 76]
    w = round((trab[0]["pct_min"] + trab[0]["pct_max"]) / 200 * ftp)
    _enviar(cliente, atleta, [(600, 140), (trab[0]["segundos"], w), (300, 130), (trab[1]["segundos"], round(w * 0.8)), (600, 120)])
    r = cliente.get(f"/atletas/{atleta}/execucao").json()
    assert r["treino"] == t["nome"] and j["trocado"]
    assert [x["estado"] for x in r["intervalos"]] == ["no_alvo", "abaixo"]
    assert r["intervalos"][0]["media_w"] == w


def test_painel_resume_os_ultimos_dias(cliente, atleta):
    cliente.get(f"/atletas/{atleta}/hoje")
    _enviar(cliente, atleta, [(600, 150)])
    linha = next(a for a in cliente.get("/treinador/atletas").json()["atletas"] if a["wattwise_id"] == atleta)
    c = linha["cumprimento_7d"]
    assert set(c) >= {"pct", "cumpridos", "aquem", "acima", "falhados", "no_descanso", "hoje"}
    assert c["hoje"] is not None


def test_progresso_traz_as_semanas_de_cumprimento(cliente, atleta):
    cliente.get(f"/atletas/{atleta}/hoje")
    _enviar(cliente, atleta, [(1800, 180)])
    sem = cliente.get(f"/atletas/{atleta}/progresso").json()["cumprimento_semanas"]
    assert sem and sem[-1]["feita"] > 0
    assert set(sem[-1]) >= {"inicio", "feita", "planeada", "pct", "cumpridos", "aquem", "acima", "falhados", "no_descanso"}


def test_dias_sem_plano_nem_decisao_nao_contam_como_falhados(cliente, atleta):
    linha = next(a for a in cliente.get("/treinador/atletas").json()["atletas"] if a["wattwise_id"] == atleta)
    assert linha["cumprimento_7d"]["falhados"] == 0          # atleta novo: o plano começa agora
