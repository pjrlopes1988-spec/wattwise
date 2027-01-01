"""O atleta mexe no próprio plano (D-105): dias sem poder treinar e mudar um treino de dia."""
from dataclasses import replace
from datetime import timedelta

import pytest

from cenarios import CENARIOS, HOJE, INICIO
from ww.config import carregar
from ww.perfil import completar
from ww.plano import MudancaInvalida, aplicar_mudancas, gerar, mover_treino
from ww.treinos import carregar as carregar_lib

CFG = carregar()
LIB = carregar_lib()
A = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)
P = gerar(A, LIB, CFG, inicio=INICIO)
DIAS = {t.data: t for t in P.treinos()}


def _semana(i):
    seg = P.semanas[i].inicio
    return [seg + timedelta(days=k) for k in range(7)]


def test_dia_indisponivel_fica_sem_treino_e_o_resto_da_semana_ajusta():
    d = next(t.data for t in P.semanas[2].treinos if t.papel == "sessao_chave")
    p2 = gerar(replace(A, dias_indisponiveis=(d,)), LIB, CFG, inicio=INICIO)
    assert d not in {t.data for t in p2.treinos()}
    assert any(t.papel == "sessao_chave" for t in p2.semanas[2].treinos)          # a sessão-chave foi para outro dia


def test_mover_para_um_dia_livre_e_trocar_com_outro_treino():
    dias = _semana(2)
    com = [d for d in dias if d in DIAS]
    livre = next(d for d in dias if d not in DIAS)
    t = DIAS[com[0]]
    p2 = mover_treino(P, com[0], livre, CFG)
    novo = {x.data: x for x in p2.treinos()}
    assert novo[livre].treino.id == t.treino.id and com[0] not in novo
    p3 = mover_treino(P, com[0], com[1], CFG)
    novo = {x.data: x for x in p3.treinos()}
    assert novo[com[1]].treino.id == t.treino.id and novo[com[0]].treino.id == DIAS[com[1]].treino.id


def test_nao_deixa_partir_as_regras():
    dias = _semana(2)
    com = [d for d in dias if d in DIAS]
    with pytest.raises(MudancaInvalida, match="semana"):
        mover_treino(P, com[0], com[0] + timedelta(days=7), CFG)
    livre = next(d for d in dias if d not in DIAS)
    with pytest.raises(MudancaInvalida, match="treino"):
        mover_treino(P, livre, com[0], CFG)
    # dois treinos intensos juntos além do máximo de dias seguidos
    for s in P.semanas:
        altos = [t for t in s.treinos if t.alta_intensidade and t.papel != "prova"]
        if len(altos) >= 2:
            a, b = altos[0], altos[1]
            alvo = b.data + timedelta(days=1) if b.data.weekday() < 6 else b.data - timedelta(days=1)
            if alvo != a.data and alvo in [s.inicio + timedelta(days=k) for k in range(7)]:
                viz = {b.data, alvo}
                try:
                    mover_treino(P, a.data, alvo, CFG)
                except MudancaInvalida as e:
                    assert "intens" in str(e)
                break


def test_mudancas_guardadas_aplicam_se_e_as_invalidas_ficam_de_fora():
    dias = _semana(2)
    com = [d for d in dias if d in DIAS]
    livre = next(d for d in dias if d not in DIAS)
    p2, avisos = aplicar_mudancas(P, [(com[0], livre), (livre - timedelta(days=30), livre)], CFG)
    assert {x.data: x for x in p2.treinos()}[livre].treino.id == DIAS[com[0]].treino.id
    assert len(avisos) == 1
