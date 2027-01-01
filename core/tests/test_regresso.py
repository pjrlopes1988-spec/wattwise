"""Regresso depois de uma paragem (doença, lesão, pausa) (D-106)."""
from dataclasses import replace
from datetime import timedelta

from cenarios import CENARIOS, HOJE, INICIO
from ww.config import carregar
from ww.perfil import Paragem, completar
from ww.plano import gerar
from ww.regresso import estado_regresso, janela_regresso
from ww.treinos import carregar as carregar_lib

CFG = carregar()
LIB = carregar_lib()
A = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)
R = CFG.regresso


def _faixa(dias):
    return next(f for f in R.faixas if dias <= f.ate_dias)


def test_janela_cresce_com_os_dias_parado_e_a_doenca_alonga():
    d0 = INICIO + timedelta(days=14)
    curta = janela_regresso(Paragem(d0, d0 + timedelta(days=2), "pausa"), CFG)
    longa = janela_regresso(Paragem(d0, d0 + timedelta(days=13), "pausa"), CFG)
    doente = janela_regresso(Paragem(d0, d0 + timedelta(days=13), "doenca"), CFG)
    assert len(curta.leves) == _faixa(3).leves and len(longa.leves) == _faixa(14).leves
    assert len(curta.progressivos) < len(longa.progressivos)
    assert len(doente.leves) == round(_faixa(14).leves * R.fator_doenca)
    assert min(longa.leves) == d0 + timedelta(days=14)            # começa no dia a seguir
    assert max(longa.leves) < min(longa.progressivos)
    assert len(longa.parado) == 14


def test_estado_do_dia():
    d0 = INICIO + timedelta(days=14)
    p = Paragem(d0, d0 + timedelta(days=6), "doenca")
    assert estado_regresso(p, d0 + timedelta(days=3), CFG)["fase"] == "parado"
    e = estado_regresso(p, d0 + timedelta(days=7), CFG)
    assert e["fase"] == "leve" and e["dia"] == 1 and e["total"] > 1
    assert estado_regresso(p, d0 - timedelta(days=1), CFG) is None
    assert estado_regresso(p, d0 + timedelta(days=200), CFG) is None


def test_plano_sem_treino_na_paragem_e_so_leve_no_regresso():
    d0 = INICIO + timedelta(days=21)
    p = Paragem(d0, d0 + timedelta(days=9), "doenca")
    j = janela_regresso(p, CFG)
    plano = gerar(replace(A, paragem=p), LIB, CFG, inicio=INICIO)
    normal = gerar(A, LIB, CFG, inicio=INICIO)
    por_dia = {t.data: t for t in plano.treinos()}
    assert not (set(por_dia) & j.parado)
    for d in j.leves:
        if d in por_dia:
            t = por_dia[d]
            assert not t.alta_intensidade and t.minutos <= R.minutos_max_leves
    # nos dias progressivos, as sessões-chave não ficam mais difíceis do que no plano normal menos a redução
    dif_n = [t.treino.dificuldade for t in normal.treinos() if t.data in j.progressivos and t.papel == "sessao_chave"]
    dif_r = [t.treino.dificuldade for t in plano.treinos() if t.data in j.progressivos and t.papel == "sessao_chave"]
    if dif_n and dif_r:
        assert max(dif_r) <= max(dif_n)
    carga = lambda pl: sum(t.carga for t in pl.treinos() if t.data in j.leves | j.progressivos)
    assert carga(plano) < carga(normal)


def test_sem_paragem_o_plano_nao_muda():
    assert gerar(A, LIB, CFG, inicio=INICIO).registo == gerar(replace(A, paragem=None), LIB, CFG, inicio=INICIO).registo
