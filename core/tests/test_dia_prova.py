"""Dia de prova (D-113): ritmo, aquecimento, alimentação e balanço."""
from datetime import date

import pytest

from ww.config import carregar
from ww.dia_prova import balanco, guia_prova, potencia_sustentavel

CFG = carregar()


def test_potencia_sustentavel_pela_duracao():
    f = CFG.dia_prova
    assert potencia_sustentavel(250, 20, f) == pytest.approx(250 * 1.03, abs=1)
    assert potencia_sustentavel(250, 60, f) == pytest.approx(250 * 0.95, abs=1)
    assert potencia_sustentavel(250, 25, f) < potencia_sustentavel(250, 20, f)      # interpolado e monótono
    assert potencia_sustentavel(250, 5, f) == potencia_sustentavel(250, 10, f)      # fora da tabela: extremos


def test_contrarrelogio_tem_alvo_partida_e_final():
    g = guia_prova("contrarrelogio", 0.5, ftp=260, peso_kg=70, cfg=CFG)
    r = g.ritmo
    assert r.tipo == "alvo" and 250 <= r.alvo <= 262
    assert r.partida_max <= r.alvo * 1.05 and r.subidas_max > r.alvo
    assert g.aquecimento.minutos >= 15 and g.aquecimento.blocos        # prova curta: aquecimento com ativações
    assert g.alimentacao.durante_g_h == 0                              # 30 min: não precisa de comer
    assert g.alimentacao.antes_g == round(70 * CFG.dia_prova.refeicao_antes_g_kg)


def test_prova_longa_em_grupo_tem_limites_e_comida():
    g = guia_prova("btt_maratona", 4.0, ftp=250, peso_kg=68, cfg=CFG)
    assert g.ritmo.tipo == "limites" and g.ritmo.alvo is None
    assert g.ritmo.np_min < g.ritmo.np_max < 250 and g.ritmo.subidas_max <= 250
    a = g.alimentacao
    assert a.durante_g_h >= 60 and a.total_g == a.durante_g_h * 4 and a.bidoes >= 3
    assert a.carga_dias_antes_g and a.carga_dias_antes_g[0] > 68 * 6
    assert g.aquecimento.minutos <= 15


def test_sem_ftp_o_guia_usa_esforco_percebido():
    g = guia_prova("estrada", 2.5, ftp=None, peso_kg=70, cfg=CFG)
    assert g.ritmo.alvo is None and g.ritmo.np_min is None and g.ritmo.conselhos


def test_balanco_deteta_partida_forte_e_compara_com_o_alvo():
    b = balanco(disciplina="contrarrelogio", alvo=250, potencia_media=241, np=246, metade1=262, metade2=232,
                sensacao=3, problemas=["comecei_forte"], cfg=CFG)
    assert b.pacing == "forte_demais" and any("2.ª metade" in x for x in b.frases)
    assert any("abaixo do alvo" in x or "alvo" in x for x in b.frases)
    assert b.licao and "partida" in b.licao


def test_balanco_sem_potencia_usa_so_as_respostas():
    b = balanco(disciplina="estrada", alvo=None, potencia_media=None, np=None, metade1=None, metade2=None,
                sensacao=5, problemas=["fome"], cfg=CFG)
    assert b.pacing is None and b.licao and "comer" in b.licao


def test_prova_que_ja_passou_nao_impede_editar_o_perfil():
    from dataclasses import replace
    from datetime import timedelta
    from ww.perfil import PerfilInvalido, Prova, validar
    from ww.perfil import Atleta, Equipamento, Objetivo
    a = Atleta("Teste", date(1985, 6, 2), "M", 74, "intermedio", "estrada", Objetivo("ftp"),
               (60, 90, 0, 90, 0, 180, 240), 6, Equipamento(True, True, True))
    antes = replace(a, provas=(Prova("CR Tejo", date(2027, 3, 16), "B"),))
    depois = replace(antes, peso_kg=a.peso_kg + 1, provas=antes.provas + (Prova("CR Douro", date(2027, 4, 20), "A"),))
    hoje = date(2027, 3, 20)
    validar(depois, hoje, CFG, anterior=antes)                       # a que já passou fica
    with pytest.raises(PerfilInvalido):
        validar(depois, hoje, CFG)                                   # sem anterior: criação, continua a recusar
    with pytest.raises(PerfilInvalido):                              # uma prova nova no passado continua a ser recusada
        validar(replace(depois, provas=depois.provas + (Prova("Velha", hoje - timedelta(days=2), "C"),)), hoje, CFG, anterior=antes)
