"""Treino direcionado para a disciplina (D-104): estrada, BTT XCO, BTT XCM, contrarrelógio, cronoescalada.
Com provas, manda a disciplina da prova mais próxima; sem provas, a principal e as outras que o atleta faz."""
from dataclasses import replace
from datetime import date, timedelta

from cenarios import CENARIOS, HOJE, INICIO
from ww.config import carregar
from ww.perfil import Prova, completar, disciplina_alvo
from ww.plano import gerar
from ww.treinos import carregar as carregar_lib

CFG = carregar()
LIB = carregar_lib()
BASE = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)


def test_disciplina_alvo_segue_a_prova_mais_proxima():
    a = replace(BASE, disciplina="estrada", provas=(
        Prova("XCO regional", INICIO + timedelta(days=40), "B", disciplina="btt_xco"),
        Prova("Cronoescalada", INICIO + timedelta(days=80), "A", disciplina="cronoescalada"),
        Prova("Sem tipo", INICIO + timedelta(days=100), "C")))
    assert disciplina_alvo(a, INICIO) == "btt_xco"
    assert disciplina_alvo(a, INICIO + timedelta(days=41)) == "cronoescalada"
    assert disciplina_alvo(a, INICIO + timedelta(days=90)) == "estrada"           # prova sem tipo: a principal
    assert disciplina_alvo(a, INICIO + timedelta(days=200)) == "estrada"          # depois das provas


def test_todas_as_disciplinas_tem_treinos_proprios_na_biblioteca():
    for d in ("estrada", "btt_xco", "btt_maratona", "contrarrelogio", "cronoescalada"):
        proprios = [t for t in LIB.values() if d in t.disciplinas and t.ambiente == "outdoor"]
        assert len(proprios) >= 4, d
        assert len({t.tipo for t in proprios}) >= 2, d


def _disciplinas_das_sessoes(p):
    return [d for t in p.treinos() if t.papel == "sessao_chave"
            for d in next(iter(t.opcoes().values())).disciplinas]


def test_plano_usa_treinos_da_disciplina_e_nao_os_de_outras():
    for d in ("btt_xco", "contrarrelogio", "cronoescalada", "btt_maratona", "estrada"):
        p = gerar(replace(BASE, disciplina=d, provas=()), LIB, CFG, inicio=INICIO)
        ds = _disciplinas_das_sessoes(p)
        assert d in ds, d
        assert all(x == d for x in ds), (d, set(ds))


def test_com_duas_disciplinas_sem_provas_treina_as_duas():
    p = gerar(replace(BASE, disciplina="estrada", outras_disciplinas=("btt_xco",), provas=()), LIB, CFG, inicio=INICIO)
    assert {"estrada", "btt_xco"} <= set(_disciplinas_das_sessoes(p))


def test_com_prova_de_btt_as_semanas_antes_sao_de_btt():
    prova = Prova("XCO", INICIO + timedelta(days=56), "A", disciplina="btt_xco")
    p = gerar(replace(BASE, disciplina="estrada", outras_disciplinas=("btt_xco",), provas=(prova,)), LIB, CFG, inicio=INICIO)
    antes = [d for t in p.treinos() if t.papel == "sessao_chave" and t.data < prova.data
             for d in next(iter(t.opcoes().values())).disciplinas]
    assert antes and set(antes) == {"btt_xco"}
