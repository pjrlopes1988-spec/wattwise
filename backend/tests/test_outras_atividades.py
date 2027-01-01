"""Corrida e ginásio do Intervals contam na Fadiga, não na Condição (D-119)."""
from test_intervals import IntervalsFalso, _app_fixa


def _forma(c, aid):
    return c.get(f"/atletas/{aid}/intervals/comparar").json()["forma"]


def test_corrida_conta_na_fadiga_e_nao_na_condicao():
    base, com = IntervalsFalso(), IntervalsFalso()
    for f in (base, com):
        f.lista[1].update(icu_training_load=26, icu_ctl=40.0, icu_atl=50.0)
    com.lista[2].update(icu_training_load=60, moving_time=3600)          # i3: corrida a 02/12
    com.lista.append({"id": "i9", "type": "WeightTraining", "start_date_local": "2026-12-02T19:00:00",
                      "icu_training_load": 20, "moving_time": 2700})
    com.lista.append({"id": "i10", "type": "Walk", "start_date_local": "2026-12-02T12:00:00", "icu_training_load": 10})
    c1, a1 = _app_fixa(base, "2026-12-05")
    c2, a2 = _app_fixa(com, "2026-12-05")
    c1.post(f"/atletas/{a1}/intervals/sincronizar", params={"dias": 30})
    j = c2.post(f"/atletas/{a2}/intervals/sincronizar", params={"dias": 30}).json()
    assert j["outras_atividades"] == 2
    assert {x["id"] for x in j["ignoradas"] if x["motivo"] == "nao_ciclismo"} == {"i10"}     # caminhar não conta
    f1, f2 = _forma(c1, a1), _forma(c2, a2)
    assert f2["condicao_wattwise"] == f1["condicao_wattwise"]
    assert f2["fadiga_wattwise"] > f1["fadiga_wattwise"] + 5
    assert f2["outros_7d"]["tipos"] == ["Walk"]
    # não repete ao sincronizar outra vez; sai na exportação
    assert c2.post(f"/atletas/{a2}/intervals/sincronizar", params={"dias": 30}).json()["outras_atividades"] == 0
    ex = c2.get(f"/atletas/{a2}/exportar").json()["outras_atividades"]
    assert sorted(x["tipo"] for x in ex) == ["Run", "WeightTraining"]

