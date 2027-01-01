"""D-121: incerteza da carga, carga pela sensação quadrática, sono habitual, fadiga com outras atividades, eFTP."""
from datetime import date, timedelta

import pytest

from ww.config import carregar
from ww.incerteza import (aviso_fc_vs_potencia, incerteza_condicao_pct, incerteza_pct, motivo_aproximada,
                          sono_habitual)
from ww.metrics.load import serie_forma
from ww.motor import EstadoAtleta, SinaisDia, avaliar

CFG = carregar()
D = date(2027, 1, 10)


def test_motivos_de_carga_aproximada():
    assert motivo_aproximada("potencia", False, 30, CFG) is None
    assert motivo_aproximada("potencia", True, 30, CFG) == "ftp_estimado"
    assert motivo_aproximada("potencia", False, 200, CFG) == "ftp_antigo"
    assert motivo_aproximada("potencia", False, None, CFG) is None          # sem data do FTP: não se inventa
    assert motivo_aproximada("fc", False, None, CFG) == "fc"
    assert motivo_aproximada("rpe", True, None, CFG) == "sensacao"
    assert incerteza_pct("sensacao", CFG) > incerteza_pct("fc", CFG) > incerteza_pct("ftp_antigo", CFG) > 0


def test_incerteza_da_condicao_pesa_as_voltas_recentes():
    boas = [(D - timedelta(days=i), 80.0, 0.0) for i in range(1, 30)]
    assert incerteza_condicao_pct(boas, D, CFG) == 0.0
    recente_fc = boas + [(D - timedelta(days=1), 80.0, 15.0)]
    antiga_fc = boas + [(D - timedelta(days=40), 80.0, 15.0)]
    assert incerteza_condicao_pct(recente_fc, D, CFG) > incerteza_condicao_pct(antiga_fc, D, CFG) > 0


def test_aviso_quando_fc_pede_muito_mais_do_que_a_potencia():
    assert aviso_fc_vs_potencia(100, 130, 90, CFG)
    assert not aviso_fc_vs_potencia(100, 115, 90, CFG)
    assert not aviso_fc_vs_potencia(100, 160, 20, CFG)          # volta curta: não se avisa
    assert not aviso_fc_vs_potencia(100, None, 90, CFG)


def test_sono_habitual_e_sinais():
    noites = {D - timedelta(days=i): 8.0 for i in range(1, 15)}
    assert sono_habitual(noites, D, CFG) == 8.0
    assert sono_habitual({D - timedelta(days=1): 8.0}, D, CFG) is None
    p, _ = avaliar(SinaisDia(D, sono_h=6.4, sono_habitual_h=8.0), EstadoAtleta(), CFG)
    assert [x.codigo for x in p.sinais] == ["sono_curto"]                  # 1,6 h abaixo do habitual
    p, _ = avaliar(SinaisDia(D, sono_h=7.2, sono_habitual_h=8.0), EstadoAtleta(), CFG)
    assert p.estado == "verde"
    p, _ = avaliar(SinaisDia(D, sono_h=7.2, sono_habitual_h=8.0, noites_abaixo_seguidas=3), EstadoAtleta(), CFG)
    assert [x.codigo for x in p.sinais] == ["sono_curto_seguido"]
    p, _ = avaliar(SinaisDia(D, sono_h=5.5, sono_habitual_h=6.0), EstadoAtleta(), CFG)
    assert [x.codigo for x in p.sinais] == ["sono_curto"]                  # abaixo das 6 h conta sempre


def test_corrida_e_ginasio_so_na_fadiga_na_serie_do_progresso():
    cargas = {D - timedelta(days=i): 60.0 for i in range(20)}
    so = serie_forma(cargas, CFG.carga_forma, fim=D)[-1]
    com = serie_forma(cargas, CFG.carga_forma, fim=D, cargas_so_fadiga={D - timedelta(days=1): 80.0})[-1]
    assert com.condicao == pytest.approx(so.condicao) and com.fadiga > so.fadiga


def test_carga_pela_sensacao_quadratica():
    assert CFG.carga_forma.rpe_forma == "quadratica"
    r = 9 / CFG.carga_forma.rpe_limiar
    assert r * r * 100 == pytest.approx(165.3, abs=0.1)        # 1 h a RPE 9 (antes: 128,6)


def test_esforco_recente_perto_do_melhor_conta_como_recente():
    from ww.ftp_proposta import ha_esforco_recente
    velho = (D - timedelta(days=50), 1200, 215.0)
    assert ha_esforco_recente([velho, (D - timedelta(days=6), 1200, 210.0)], D, CFG)        # 98% do melhor
    assert not ha_esforco_recente([velho, (D - timedelta(days=6), 1200, 190.0)], D, CFG)    # 88%: não foi a fundo
    assert not ha_esforco_recente([velho, (D - timedelta(days=6), 60, 400.0)], D, CFG)      # curto demais
    assert not ha_esforco_recente([velho], D, CFG)
