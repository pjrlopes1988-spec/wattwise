"""Horas por semana → minutos em cada dia (D-092)."""
import pytest

from ww.config import carregar
from ww.horas import HorasInvalidas, repartir_horas

CFG = carregar()
SEG, TER, QUA, QUI, SEX, SAB, DOM = range(7)


def test_reparte_as_horas_pelos_dias_escolhidos():
    d = repartir_horas(8, [TER, QUI, SAB, DOM], DOM, CFG)
    assert len(d) == 7 and d[SEG] == d[QUA] == d[SEX] == 0
    assert sum(d) == 8 * 60
    assert d[DOM] > d[SAB] > d[TER] == d[QUI]          # dia longo > outro dia de fim de semana > dias úteis
    assert all(m % CFG.plano.arredondar_min == 0 for m in d)


def test_dia_longo_ao_sabado():
    d = repartir_horas(6, [SEG, QUA, SEX, SAB, DOM], SAB, CFG)
    assert d[SAB] == max(d) and d[SAB] > d[DOM] and sum(d) == 360


def test_sem_fim_de_semana_o_dia_longo_continua_a_ser_o_maior():
    d = repartir_horas(5, [SEG, TER, QUA, QUI], QUA, CFG)
    assert d[QUA] == max(d) and sum(d) == 300 and d[SAB] == d[DOM] == 0


def test_cada_dia_tem_pelo_menos_o_treino_minimo():
    d = repartir_horas(4, [SEG, TER, QUA, QUI, SEX, SAB, DOM], DOM, CFG)
    assert min(m for m in d if m) >= CFG.plano.duracao_minima_treino_min and sum(d) == 240


def test_um_so_dia():
    assert repartir_horas(2.5, [DOM], DOM, CFG) == (0, 0, 0, 0, 0, 0, 150)


@pytest.mark.parametrize("horas,dias,longo", [
    (1, [SEG, DOM], DOM),                 # abaixo do mínimo de horas
    (40, [DOM], DOM),                     # acima do máximo
    (8, [], None),                        # nenhum dia
    (8, [SEG, TER], DOM),                 # dia longo fora dos dias escolhidos
    (2, [0, 1, 2, 3, 4, 5, 6], DOM),      # 7 dias × 30 min não cabem em 2 h
])
def test_recusa_combinacoes_impossiveis(horas, dias, longo):
    with pytest.raises(HorasInvalidas):
        repartir_horas(horas, dias, longo, CFG)
