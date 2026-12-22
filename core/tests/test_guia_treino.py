"""Guia do treino: o que é, no que ajuda, como se faz (D-082)."""
import pytest

from ww.config import carregar as carregar_config
from ww.guia_treino import guiar
from ww.treinos import Passo, Treino, carregar

CFG = carregar_config()
LIB = carregar()


def _t(tipo, passos, amb="indoor", tid="x"):
    return Treino(id=tid, nome="Teste", tipo=tipo, dificuldade=3, ambiente=amb, passos=tuple(passos))


def test_todos_os_treinos_da_biblioteca_tem_guia_completo():
    for t in LIB.values():
        g = guiar(t, ftp=250, fc_limiar=165, potencia=True, cfg=CFG)
        assert g["objetivo"] and g["ajuda"] and g["como"] and g["sensacao"], t.id
        assert all(isinstance(x, str) and x for x in g["ajuda"] + g["como"] + g["dicas"]), t.id


def test_estrutura_aquecimento_blocos_repetidos_e_arrefecimento():
    t = _t("vo2max", [Passo(600, 45, 70, rampa="sobe")] + [Passo(240, 110, 110), Passo(240, 50, 50)] * 5 + [Passo(300, 50, 50)])
    g = guiar(t, ftp=200, fc_limiar=None, potencia=True, cfg=CFG)
    assert g["como"][0].startswith("Aquecimento: 10 min")
    assert any(l.startswith("5 × 4 min a 220 W") and "4 min a 100 W" in l for l in g["como"])
    assert g["como"][-1].startswith("Arrefecimento: 5 min")
    assert "VO2máx" in g["objetivo"]


def test_sem_ftp_usa_percentagem_do_ftp():
    t = _t("limiar", [Passo(600, 50, 50), Passo(1200, 95, 100), Passo(300, 50, 50)])
    g = guiar(t, ftp=None, fc_limiar=None, potencia=True, cfg=CFG)
    assert any("95–100% do FTP" in l for l in g["como"])


def test_sem_potenciometro_usa_fc():
    t = _t("tempo", [Passo(600, 50, 50), Passo(1200, 80, 85), Passo(300, 50, 50)], amb="outdoor")
    g = guiar(t, ftp=250, fc_limiar=160, potencia=False, cfg=CFG)
    assert any("bpm" in l for l in g["como"])


@pytest.mark.parametrize("tipo,palavra", [("recuperacao", "recuperar"), ("resistencia", "base aeróbia"), ("tempo", "ritmo"),
                                          ("sweetspot", "FTP"), ("limiar", "FTP"), ("vo2max", "VO2máx"),
                                          ("anaerobio", "ataques"), ("forca", "força"), ("teste", "FTP")])
def test_ajuda_fala_do_que_o_tipo_desenvolve(tipo, palavra):
    t = _t(tipo, [Passo(600, 50, 50), Passo(600, 85, 85), Passo(300, 50, 50)])
    g = guiar(t, ftp=250, fc_limiar=None, potencia=True, cfg=CFG)
    assert palavra.lower() in (" ".join(g["ajuda"]) + g["objetivo"]).lower()


def test_caracteristicas_detetadas():
    cad = _t("sweetspot", [Passo(600, 50, 50), Passo(480, 85, 88, cadencia=(55, 65)), Passo(300, 50, 50)])
    assert any("cadência baixa" in x.lower() for x in guiar(cad, ftp=250, fc_limiar=None, potencia=True, cfg=CFG)["ajuda"])
    spr = _t("anaerobio", [Passo(600, 50, 50)] + [Passo(15, 200, 200), Passo(285, 50, 50)] * 6 + [Passo(300, 50, 50)])
    assert any("sprint" in x.lower() for x in guiar(spr, ftp=250, fc_limiar=None, potencia=True, cfg=CFG)["ajuda"])


def test_dicas_de_comida_so_em_treinos_longos_e_ventoinha_no_rolo():
    curto = guiar(_t("resistencia", [Passo(3600, 65, 70)]), ftp=250, fc_limiar=None, potencia=True, cfg=CFG)
    longo = guiar(_t("resistencia", [Passo(3 * 3600, 65, 70)], amb="outdoor"), ftp=250, fc_limiar=None, potencia=True, cfg=CFG)
    assert not any("hidratos" in d for d in curto["dicas"]) and any("hidratos" in d for d in longo["dicas"])
    assert any("ventoinha" in d for d in curto["dicas"]) and not any("ventoinha" in d for d in longo["dicas"])


def test_series_agrupadas():
    serie = [Passo(90, 96, 96), Passo(90, 104, 104)] * 3
    t = _t("limiar", [Passo(600, 50, 50)] + (serie + [Passo(300, 55, 55)]) * 3 + [Passo(480, 50, 50)])
    como = guiar(t, ftp=200, fc_limiar=None, potencia=True, cfg=CFG)["como"]
    assert len(como) == 3, como
    assert como[1].startswith("3 séries de: 3 × (1 min 30 s a 192 W") and "Entre séries: 5 min a 110 W" in como[1]
