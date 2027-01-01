"""Porque é que o plano mudou? (D-115)"""
from datetime import date

from ww.config import carregar
from ww.historico_plano import diferencas, registar

CFG = carregar()
H = date(2027, 1, 4)
T = lambda n, m=60, tipo="resistencia": {"nome": n, "tipo": tipo, "minutos": m, "papel": "x"}  # noqa: E731


def _reg(hist, antes, depois, motivo="prova_nova", hoje=H):
    c = CFG.historico_plano
    return registar(hist, antes, depois, hoje, motivo, c.motivos[motivo], c.janela_dias, c.tolerancia_min, c.maximo_registos)


def test_diferencas_dia_a_dia_e_tolerancia():
    antes = {"2027-01-04": T("Tejo"), "2027-01-05": T("Bornes", 60, "limiar"), "2027-01-06": T("Mondego", 40)}
    depois = {"2027-01-04": T("Tejo", 63), "2027-01-05": T("Mondego", 40, "recuperacao"), "2027-01-07": T("Douro")}
    d = diferencas(antes, depois, H, date(2027, 1, 18), 5)
    assert [x["data"] for x in d] == ["2027-01-05", "2027-01-06", "2027-01-07"]
    assert d[1]["depois"] is None and d[2]["antes"] is None


def test_regista_com_motivo_sem_foto_anterior_nao_regista_e_junta_no_mesmo_dia():
    a = {"2027-01-05": T("Bornes")}
    assert _reg([], None, a) == []
    h = _reg([], a, {"2027-01-05": T("Tejo")})
    assert len(h) == 1 and h[0]["texto"] == CFG.historico_plano.motivos["prova_nova"]
    h = _reg(h, {"2027-01-05": T("Tejo")}, {"2027-01-05": T("Douro")})
    assert len(h) == 1 and h[0]["mudancas"][0]["antes"]["nome"] == "Bornes" and h[0]["mudancas"][0]["depois"]["nome"] == "Douro"
    h = _reg(h, {"2027-01-05": T("Douro")}, {"2027-01-05": T("Bornes")})
    assert h == []                                                     # voltou ao que era: não há mudança
    assert _reg([], a, dict(a)) == []


def test_dias_passados_e_dias_que_entram_na_janela_nao_contam():
    antes = {"2027-01-03": T("Velho"), "2027-01-05": T("Bornes")}
    depois = {"2027-01-05": T("Bornes"), "2027-01-19": T("Novo")}      # 19 entra na janela com o tempo
    assert _reg([], antes, depois) == []
