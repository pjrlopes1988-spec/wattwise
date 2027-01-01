"""Execução do treino intervalo a intervalo (D-101): cada intervalo de trabalho do treino proposto
é procurado na volta (pela duração) e comparado com o alvo em watts."""
import numpy as np

from ww.config import carregar
from ww.cumprimento import resumir_dias
from ww.execucao import comparar_intervalos
from ww.treinos import Passo

CFG = carregar()
FTP = 250
SS = [Passo(600, 50, 60), Passo(1200, 88, 94), Passo(300, 50, 55), Passo(1200, 88, 94), Passo(600, 50, 55)]


def _volta(blocos):
    return np.concatenate([np.full(s, float(w)) for s, w in blocos])


def test_dois_intervalos_no_alvo_mesmo_com_aquecimento_mais_longo():
    pot = _volta([(900, 140), (1200, 228), (400, 130), (1200, 230), (600, 120)])   # aquecimento de 15 min
    r = comparar_intervalos(SS, pot, FTP, CFG)
    assert [x.estado for x in r] == ["no_alvo", "no_alvo"]
    assert r[0].alvo_w == (220, 235) and r[0].media_w == 228 and r[0].inicio_s == 900
    assert r[1].inicio_s == 2500


def test_segundo_intervalo_quebra_a_meio():
    pot = _volta([(600, 140), (1200, 228), (300, 130), (720, 228), (480, 185), (600, 120)])
    r = comparar_intervalos(SS, pot, FTP, CFG)
    assert r[0].estado == "no_alvo"
    assert r[1].estado == "abaixo" and r[1].quebra_min == 12


def test_acima_do_alvo():
    pot = _volta([(600, 140), (1200, 260), (300, 130), (1200, 228), (600, 120)])
    assert [x.estado for x in comparar_intervalos(SS, pot, FTP, CFG)] == ["acima", "no_alvo"]


def test_intervalo_nao_feito():
    pot = _volta([(600, 140), (1200, 228), (2400, 140)])
    r = comparar_intervalos(SS, pot, FTP, CFG)
    assert [x.estado for x in r] == ["no_alvo", "nao_feito"] and r[1].media_w is None


def test_varios_intervalos_iguais_ficam_pela_ordem():
    vo2 = [Passo(600, 50, 60)] + [Passo(240, 106, 120), Passo(240, 50, 55)] * 3
    pot = _volta([(600, 140), (240, 280), (240, 120), (240, 285), (240, 120), (240, 240), (240, 120)])
    r = comparar_intervalos(vo2, pot, FTP, CFG)
    assert [x.n for x in r] == [1, 2, 3] and [x.estado for x in r] == ["no_alvo", "no_alvo", "abaixo"]


def test_sem_intervalos_de_trabalho_ou_sem_potencia():
    z2 = [Passo(3600, 56, 75)]
    assert comparar_intervalos(z2, _volta([(3600, 160)]), FTP, CFG) == []
    assert comparar_intervalos(SS, np.full(4000, np.nan), FTP, CFG) == []
    assert comparar_intervalos(SS, _volta([(600, 200)]), FTP, CFG)[0].estado == "nao_feito"   # volta curta


def test_resumo_dos_ultimos_dias():
    r = resumir_dias([(80, 80), (50, 80), (0, 60), (120, 80), (40, 0), (0, 0)], CFG)
    assert (r.cumpridos, r.aquem, r.acima, r.falhados, r.no_descanso) == (1, 1, 1, 1, 1)
    assert r.pct == round((80 + 50 + 0 + 120 + 40) / (80 + 80 + 60 + 80) * 100)


def test_semanas_de_cumprimento():
    from datetime import date, timedelta
    from ww.cumprimento import semanas_cumprimento
    hoje = date(2027, 1, 13)                                   # quarta-feira
    seg = date(2027, 1, 11)
    dias = {seg - timedelta(days=7): (80, 80), seg - timedelta(days=6): (40, 80),     # semana anterior
            seg: (90, 80), seg + timedelta(days=1): (0, 70)}                           # semana atual
    r = semanas_cumprimento(dias, hoje, 3, CFG)
    assert [x.inicio for x in r] == [seg - timedelta(days=7), seg]                    # semanas sem nada não aparecem
    assert r[0].resumo.pct == 75 and r[0].resumo.cumpridos == 1 and r[0].resumo.aquem == 1
    assert r[1].feita == 90 and r[1].planeada == 150 and r[1].resumo.falhados == 1
