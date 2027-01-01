"""Comparar com o Intervals (D-118): volta a volta, a partir da lista de atividades do Intervals."""
from test_intervals import IntervalsFalso, _app_fixa


def test_compara_as_voltas_importadas():
    falso = IntervalsFalso()
    c, aid = _app_fixa(falso, "2026-12-05")
    assert c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30}).status_code == 200
    # i1: 1 h a 250 W com FTP 250 → carga 100; o Intervals diz o mesmo. i2: 30 min a 200 W; o Intervals com FTP 280.
    falso.lista[0].update(icu_training_load=100, icu_weighted_avg_watts=250, icu_intensity=100.0, icu_ftp=250,
                          power_load=100, icu_ctl=62.0, icu_atl=75.0)
    falso.lista[1].update(icu_training_load=26, icu_weighted_avg_watts=200, icu_intensity=71.4, icu_ftp=280,
                          power_load=26, icu_ctl=61.0, icu_atl=72.0)
    r = c.get(f"/atletas/{aid}/intervals/comparar").json()
    assert r["n"] == 2 and r["dentro"] == 1
    fora = next(x for x in r["linhas"] if x["fora"])
    assert fora["data"] == "2026-12-03" and "FTP diferente" in fora["motivos"][0] and "bate certo" in fora["motivos"][0]
    assert r["forma"]["condicao_intervals"] == 61.0 and r["forma"]["condicao_wattwise"] is not None
    assert "1 de 2" in r["conclusao"]


def test_sem_ligacao():
    falso = IntervalsFalso()
    c, aid = _app_fixa(falso, "2026-12-05")
    c.delete(f"/atletas/{aid}/intervals")
    assert c.get(f"/atletas/{aid}/intervals/comparar").status_code == 409


def test_fadiga_com_corrida_no_intervals_e_volta_curta_fora():
    falso = IntervalsFalso()
    c, aid = _app_fixa(falso, "2026-12-05")
    c.post(f"/atletas/{aid}/intervals/sincronizar", params={"dias": 30})
    falso.lista[0].update(icu_training_load=100, icu_weighted_avg_watts=250, icu_intensity=100.0, icu_ftp=250)
    falso.lista[1].update(icu_training_load=31, icu_weighted_avg_watts=200, icu_intensity=80.0, icu_ftp=250,
                          icu_ctl=40.0, icu_atl=90.0)
    falso.lista[2].update(type="Walk", icu_training_load=50)       # caminhada a 02/12: a Wattwise não a conta
    r = c.get(f"/atletas/{aid}/intervals/comparar").json()
    assert r["forma"]["outros_7d"] == {"n": 1, "carga": 50.0, "tipos": ["Walk"]}
    assert "fora da bicicleta" in r["conclusao"]
