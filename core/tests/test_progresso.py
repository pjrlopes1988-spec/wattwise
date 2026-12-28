"""Dados do ecrã Progresso (D-089): cálculos determinísticos sobre as voltas e o bem-estar já guardados."""

from datetime import date, timedelta

import pytest

from ww.config import carregar
from ww.progresso import Volta, bem_estar, curva, recordes, semanas, zonas

CFG = carregar()
HOJE = date(2026, 12, 28)   # segunda-feira


def v(dias_atras: int, horas: float = 1.0, carga: float = 50.0, esforcos=(), zonas7=None) -> Volta:
    return Volta(HOJE - timedelta(days=dias_atras), int(horas * 3600), carga, tuple(esforcos), zonas7)


# ------------------------------------------------------------ semanas
def test_semanas_agrupa_por_semana_de_segunda_a_domingo_e_inclui_semanas_vazias():
    voltas = [v(0, 1.5, 80), v(1, 2, 100), v(2, 1, 40), v(15, 3, 150)]   # hoje (seg), dom, sáb, há 2 semanas
    s = semanas(voltas, HOJE, 4)
    assert [x.inicio for x in s] == [date(2026, 12, 7), date(2026, 12, 14), date(2026, 12, 21), date(2026, 12, 28)]
    assert s[-1].horas == 1.5 and s[-1].carga == 80 and s[-1].voltas == 1
    assert s[-2].horas == 3 and s[-2].carga == 140 and s[-2].voltas == 2
    assert s[0].voltas == 1 and s[0].horas == 3 and s[-3].voltas == 0 and s[-3].horas == 0   # 13/12 é domingo


def test_semanas_ignora_carga_desconhecida():
    s = semanas([Volta(HOJE, 3600, None, (), None)], HOJE, 1)
    assert s[0].carga == 0 and s[0].horas == 1 and s[0].voltas == 1


# ------------------------------------------------------------ curva de potência
def test_curva_melhor_da_janela_e_da_janela_anterior():
    voltas = [v(10, esforcos=[(60, 400), (300, 300)]), v(30, esforcos=[(60, 420)]),
              v(100, esforcos=[(60, 390), (300, 320)]), v(400, esforcos=[(60, 500)])]
    c = curva(voltas, HOJE, 90, (60, 300, 1200))
    assert [(p.duracao_s, p.atual, p.anterior) for p in c] == [(60, 420, 390), (300, 300, 320), (1200, None, None)]


def test_curva_janela_inclui_o_proprio_dia_limite():
    c = curva([v(89, esforcos=[(5, 900)]), v(90, esforcos=[(5, 1000)])], HOJE, 90, (5,))
    assert c[0].atual == 900 and c[0].anterior == 1000


# ------------------------------------------------------------ recordes
def test_recordes_so_quando_o_esforco_recente_supera_todo_o_historico_anterior():
    voltas = [v(3, esforcos=[(60, 450), (300, 310), (1200, 260)]),
              v(50, esforcos=[(60, 440), (300, 330)]), v(200, esforcos=[(1200, 250)])]
    r = recordes(voltas, HOJE, 28, (60, 300, 1200))
    assert [(x.duracao_s, x.potencia, x.anterior, x.data) for x in r] == [
        (60, 450, 440, HOJE - timedelta(days=3)), (1200, 260, 250, HOJE - timedelta(days=3))]


def test_recorde_sem_historico_anterior_nao_conta():
    assert recordes([v(2, esforcos=[(60, 400)])], HOJE, 28, (60,)) == []


# ------------------------------------------------------------ zonas
def test_zonas_soma_os_ultimos_dias_e_agrupa_em_tres():
    voltas = [v(1, zonas7=[600, 1200, 300, 300, 60, 30, 10]), v(5, zonas7=[0, 600, 0, 0, 0, 0, 0]),
              v(40, zonas7=[9999, 0, 0, 0, 0, 0, 0]), v(2, zonas7=None)]
    z = zonas(voltas, HOJE, 28, CFG.seiler.potencia_ultima_zona)
    assert z.segundos == (600, 1800, 300, 300, 60, 30, 10)
    assert (z.baixa_s, z.limiar_s, z.alta_s) == (2400, 600, 100)
    assert z.voltas == 2


def test_zonas_sem_dados():
    z = zonas([v(1)], HOJE, 28, CFG.seiler.potencia_ultima_zona)
    assert z.segundos == (0,) * 7 and z.voltas == 0


# ------------------------------------------------------------ bem-estar
def test_bem_estar_medias_7_e_28_dias_e_serie():
    dados = {HOJE - timedelta(days=i): {"rmssd": 60.0 if i < 7 else 50.0, "fc_repouso": 50, "sono_h": 7.0}
             for i in range(28)}
    dados[HOJE - timedelta(days=40)] = {"rmssd": 10.0}           # fora da janela
    b = bem_estar(dados, HOJE, 28)
    vfc = b["rmssd"]
    assert vfc.media_7d == 60 and vfc.media_28d == pytest.approx((7 * 60 + 21 * 50) / 28)
    assert len(vfc.serie) == 28 and vfc.serie[0][0] == HOJE - timedelta(days=27) and vfc.serie[-1] == (HOJE, 60.0)
    assert b["fc_repouso"].media_7d == 50 and b["sono_h"].media_28d == 7


def test_bem_estar_sem_medicoes_devolve_vazio():
    b = bem_estar({HOJE: {"questionario": {"pernas": 3}}}, HOJE, 28)
    assert b["rmssd"].media_7d is None and b["rmssd"].serie == ()


def test_config_duracoes_do_progresso_sao_guardadas_em_cada_volta():
    assert set(CFG.progresso.duracoes_curva_s) <= set(CFG.eftp.duracoes_curva_s)
