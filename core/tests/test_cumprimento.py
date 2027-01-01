"""Treino feito comparado com o planeado (D-100): cumprido, aquém, acima, ou treino em dia de descanso."""
import pytest

from ww.config import carregar
from ww.cumprimento import avaliar_cumprimento

CFG = carregar()


def test_sem_voltas_nao_ha_avaliacao():
    assert avaliar_cumprimento(0, 80, CFG) is None


@pytest.mark.parametrize("feita,planeada,codigo", [
    (80, 80, "cumprido"),
    (68, 80, "cumprido"),          # 85 %: dentro da margem
    (60, 80, "aquem"),             # 75 %
    (100, 80, "cumprido"),         # 125 %: ainda dentro
    (110, 80, "acima"),            # 137 %
    (160, 38, "acima"),
])
def test_compara_com_o_planeado(feita, planeada, codigo):
    c = avaliar_cumprimento(feita, planeada, CFG)
    assert c.codigo == codigo and c.pct == round(feita / planeada * 100)


def test_dia_de_descanso():
    assert avaliar_cumprimento(20, 0, CFG).codigo == "descanso_leve"      # rodar leve não conta como falha
    c = avaliar_cumprimento(90, 0, CFG)
    assert c.codigo == "treinou_no_descanso" and c.pct is None


def test_limites_vem_da_configuracao():
    c = CFG.cumprimento
    assert 0 < c.aquem_abaixo_de < 1 < c.acima_de and c.carga_tolerada_descanso > 0
