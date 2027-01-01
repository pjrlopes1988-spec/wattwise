"""O atleta mexe no próprio plano (D-105)."""
from datetime import date, timedelta


def _semana_com_treinos(c, aid):
    p = c.get(f"/atletas/{aid}/plano").json()
    hoje = date.today()
    for s in p["semanas"]:
        seg = date.fromisoformat(s["inicio"])
        if seg <= hoje:
            continue
        dias = {t["data"]: t for t in s["treinos"]}
        livres = [(seg + timedelta(days=k)).isoformat() for k in range(7) if (seg + timedelta(days=k)).isoformat() not in dias]
        com = [d for d, t in dias.items() if t["papel"] != "prova"]
        if com and livres:
            return dias, com, livres
    raise AssertionError("sem semana útil")


def test_mover_treino_e_desfazer(cliente, atleta):
    dias, com, livres = _semana_com_treinos(cliente, atleta)
    r = cliente.post(f"/atletas/{atleta}/plano/mover", json={"de": com[0], "para": livres[0]})
    assert r.status_code == 200, r.text
    novo = {t["data"]: t for s in cliente.get(f"/atletas/{atleta}/plano").json()["semanas"] for t in s["treinos"]}
    assert novo[livres[0]]["opcoes"][0]["id"] == dias[com[0]]["opcoes"][0]["id"] and com[0] not in novo
    assert cliente.get(f"/atletas/{atleta}").json()["mudancas"] == [[com[0], livres[0]]]
    assert cliente.delete(f"/atletas/{atleta}/plano/mover").status_code == 200
    novo = {t["data"]: t for s in cliente.get(f"/atletas/{atleta}/plano").json()["semanas"] for t in s["treinos"]}
    assert com[0] in novo


def test_mover_recusa_passado_e_outra_semana(cliente, atleta):
    ontem = (date.today() - timedelta(days=1)).isoformat()
    assert cliente.post(f"/atletas/{atleta}/plano/mover", json={"de": ontem, "para": date.today().isoformat()}).status_code == 422
    dias, com, livres = _semana_com_treinos(cliente, atleta)
    longe = (date.fromisoformat(com[0]) + timedelta(days=7)).isoformat()
    r = cliente.post(f"/atletas/{atleta}/plano/mover", json={"de": com[0], "para": longe})
    assert r.status_code == 422 and "semana" in r.json()["detail"]


def test_dias_indisponiveis(cliente, atleta):
    dias, com, _ = _semana_com_treinos(cliente, atleta)
    ontem = (date.today() - timedelta(days=1)).isoformat()
    r = cliente.put(f"/atletas/{atleta}/indisponiveis", json={"datas": [com[0], ontem, com[0]]})
    assert r.status_code == 200 and r.json()["datas"] == [com[0]]                # passado e repetidos saem
    novo = {t["data"] for s in cliente.get(f"/atletas/{atleta}/plano").json()["semanas"] for t in s["treinos"]}
    assert com[0] not in novo
    r = cliente.post(f"/atletas/{atleta}/plano/mover", json={"de": com[1] if len(com) > 1 else com[0], "para": com[0]})
    assert r.status_code == 422
