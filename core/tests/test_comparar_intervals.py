"""Comparar com o Intervals (D-118)."""
from ww.comparar_intervals import comparar_volta, resumir


def test_volta_igual_fica_dentro():
    x = comparar_volta("2027-01-02", 60, {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250, "fonte": "potencia"},
                       {"carga": 101, "np": 251, "if_": 1.0, "ftp": 250, "power_load": 101}, 5)
    assert not x.fora and not x.motivos


def test_ftp_diferente_explica_a_carga():
    x = comparar_volta("2027-01-02", 60, {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250, "fonte": "potencia"},
                       {"carga": 81, "np": 250, "if_": 0.9, "ftp": 278, "power_load": 81}, 5)
    assert x.fora and "FTP diferente" in x.motivos[0] and "bate certo" in x.motivos[0]


def test_fonte_diferente_e_resumo():
    x = comparar_volta("2027-01-03", 45, {"carga": 60, "np": 220, "if_": 0.8, "ftp": 250, "fonte": "potencia"},
                       {"carga": 40, "np": None, "if_": None, "ftp": 250, "power_load": None, "hr_load": 40}, 5)
    assert any("frequência cardíaca" in m for m in x.motivos)
    ok = comparar_volta("2027-01-02", 60, {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250, "fonte": "potencia"},
                        {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250}, 5)
    r = resumir([x, ok], None, 5)
    assert r.n == 2 and r.dentro == 1 and "1 de 2" in r.conclusao and r.linhas[0].data == "2027-01-03"
    assert "Ainda não" in resumir([], None, 5).conclusao


def test_fadiga_explicada_por_outros_desportos():
    f = {"dif_condicao": -1.0, "dif_fadiga": -15.0, "outros_7d": {"n": 2, "carga": 60.0}}
    assert "fora da bicicleta" in resumir([], f, 5).conclusao or "Ainda não" in resumir([], f, 5).conclusao
    ok = comparar_volta("2027-01-02", 60, {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250, "fonte": "potencia"},
                        {"carga": 100, "np": 250, "if_": 1.0, "ftp": 250}, 5)
    assert "2 atividade(s) fora da bicicleta" in resumir([ok], f, 5).conclusao


def test_diferenca_so_no_tempo():
    x = comparar_volta("2026-10-24", 24, {"carga": 24, "np": 261, "if_": 0.77, "ftp": 340, "fonte": "potencia", "tempo_min": 24},
                       {"carga": 21, "np": 263, "if_": 0.77, "ftp": 340, "power_load": 21, "tempo_min": 21}, 5)
    assert x.fora and "tempo contado" in x.motivos[0] and "24 min" in x.motivos[0]


def test_fadiga_dias_diferentes_ou_calculo():
    ok = comparar_volta("2027-01-01", 60, {"carga": 80, "np": 195, "if_": 0.57, "ftp": 340, "fonte": "potencia"},
                        {"carga": 79, "np": 195, "if_": 0.57, "ftp": 340}, 5)
    f = {"dif_fadiga": -15.0, "outros_7d": {"n": 0, "carga": 0.0}, "dias_diferentes": [{"data": "2026-12-29", "wattwise": 0, "intervals": 70}]}
    assert "29/12: 0 vs 70" in resumir([ok], f, 5).conclusao
    f["dias_diferentes"] = []
    assert "como o Intervals calcula" in resumir([ok], f, 5).conclusao
