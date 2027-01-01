"""Objetivos do atleta (D-117): cada um muda as fases, os tipos de sessão de qualidade e a rampa."""
from dataclasses import replace
from datetime import date

import pytest

from ww.config import carregar
from ww.perfil import Atleta, Equipamento, Objetivo
from ww.plano import gerar
from ww.treinos import carregar as carregar_lib

CFG = carregar()
LIB = carregar_lib()
HOJE = date(2027, 1, 4)


def _plano(obj, condicao=40.0, nivel="intermedio"):
    a = Atleta("Teste", date(1985, 6, 2), "M", 74, nivel, "estrada", Objetivo(obj),
               (60, 90, 60, 90, 0, 120, 240), 6, Equipamento(True, True, True))
    return gerar(a, LIB, CFG, inicio=HOJE, condicao_inicial=condicao, fadiga_inicial=condicao)


def _chave(p, semanas=None):
    ss = p.semanas if semanas is None else p.semanas[:semanas]
    return [t for s in ss for t in s.treinos if t.papel == "sessao_chave"]


@pytest.mark.parametrize("obj", ["ftp", "peso", "resistencia", "saude", "subir", "recomecar", "grupo"])
def test_todos_os_objetivos_geram_plano(obj):
    assert _plano(obj).semanas


def test_peso_e_resistencia_so_base():
    for obj in ("peso", "resistencia"):
        assert {s.fase for s in _plano(obj).semanas} <= {"base", "recuperacao"}


def test_recomecar_base_longa_sem_intensidade_no_inicio_e_rampa_suave():
    o = CFG.plano.objetivos["recomecar"]
    p = _plano("recomecar", condicao=40.0)
    assert {s.fase for s in p.semanas[: o.semanas_base]} <= {"base", "recuperacao"}     # 6 semanas de calendário
    assert p.semanas[o.semanas_base].fase != "base" or len(p.semanas) <= o.semanas_base
    assert not [t for t in _chave(p, o.semanas_sem_intensidade) if t.treino.tipo != "teste"]
    assert not any(t.alta_intensidade and t.papel != "teste" for s in p.semanas[: o.semanas_sem_intensidade] for t in s.treinos)
    normal = _plano("ftp", condicao=40.0)
    assert p.semanas[2].carga_alvo <= normal.semanas[2].carga_alvo


def test_subir_e_grupo_mudam_os_tipos_na_construcao():
    def tipos(obj):
        p = _plano(obj)
        return {t.treino.tipo for s in p.semanas if s.fase == "construcao" for t in s.treinos if t.papel == "sessao_chave"}
    assert tipos("subir") & {"vo2max", "limiar"} and tipos("subir") <= set(CFG.plano.objetivos["subir"].tipos["construcao"])
    assert tipos("grupo") & {"vo2max", "anaerobio"}
    assert tipos("saude") <= set(CFG.plano.objetivos["saude"].tipos["construcao"])


def test_saude_no_maximo_uma_sessao_de_qualidade_por_semana():
    p = _plano("saude", nivel="avancado")
    assert all(sum(1 for t in s.treinos if t.papel == "sessao_chave") <= 1 for s in p.semanas)
