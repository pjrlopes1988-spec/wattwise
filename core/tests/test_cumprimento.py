"""Treino feito comparado com o planeado (D-100): cumprido, aquém, acima, ou treino em dia de descanso."""
import pytest

from ww.config import carregar
from ww.cumprimento import avaliar_cumprimento

CFG = carregar()


def test_sem_voltas_nao_ha_avaliacao():
    assert avaliar_cumprimento(0, 80, CFG) is None


@pytest.mark.parametrize("feita,planeada,codigo", [
    (80, 80, "cumprido"),
    (74, 80, "cumprido"),          # 92 %: dentro da margem
    (70, 80, "aquem"),             # 87 %
    (91, 80, "cumprido"),          # 114 %: ainda dentro
    (94, 80, "acima"),             # 117 %
    (160, 38, "acima"),
])
def test_compara_com_o_planeado(feita, planeada, codigo):
    c = avaliar_cumprimento(feita, planeada, CFG)
    assert c.codigo == codigo and c.pct == round(feita / planeada * 100)


def test_dia_de_descanso():
    assert avaliar_cumprimento(18, 0, CFG).codigo == "descanso_leve"      # rodar leve não conta como falha
    c = avaliar_cumprimento(90, 0, CFG)
    assert c.codigo == "treinou_no_descanso" and c.pct is None


def test_limites_vem_da_configuracao():
    c = CFG.cumprimento
    assert 0 < c.aquem_abaixo_de < 1 < c.acima_de and c.carga_tolerada_descanso > 0
