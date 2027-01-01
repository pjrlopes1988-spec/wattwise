"""Estagnação: quando o FTP não sobe, o plano muda o estímulo (D-108)."""
from datetime import date, timedelta

from cenarios import CENARIOS, HOJE, INICIO
from ww.config import carregar
from ww.estagnacao import Estimulo, avaliar_estagnacao
from ww.perfil import completar
from ww.plano import gerar
from ww.treinos import carregar as carregar_lib

CFG = carregar()
E = CFG.estagnacao
H = date(2027, 3, 1)
LIMIAR = {"sweetspot": 6, "limiar": 5, "vo2max": 1}
VO2 = {"vo2max": 6, "anaerobio": 3, "limiar": 1}


def test_progresso_ou_pouco_cumprimento_nao_e_estagnacao():
    assert avaliar_estagnacao(250, 250 * (1 + E.min_progresso_pct / 100 + 0.01), 90, LIMIAR, H, None, None, CFG) is None
    assert avaliar_estagnacao(250, 250, E.cumprimento_minimo_pct - 1, LIMIAR, H, None, None, CFG) is None
    assert avaliar_estagnacao(None, 250, 90, LIMIAR, H, None, None, CFG) is None


def test_estagnado_muda_para_o_estimulo_que_tem_faltado():
    e = avaliar_estagnacao(250, 250, 90, LIMIAR, H, None, None, CFG)
    assert e is not None and e.enfase == "vo2max" and e.tipos == tuple(E.blocos["vo2max"])
    assert e.inicio == H + timedelta(days=7 - H.weekday()) and (e.fim - e.inicio).days == 7 * E.semanas_bloco - 1
    e2 = avaliar_estagnacao(250, 249, 90, VO2, H, None, None, CFG)
    assert e2.enfase == "limiar"


def test_teste_quando_nao_ha_esforcos_maximos_recentes():
    velho = H - timedelta(days=E.dias_sem_esforco_max + 1)
    assert avaliar_estagnacao(250, 250, 90, LIMIAR, H, None, velho, CFG).teste
    assert not avaliar_estagnacao(250, 250, 90, LIMIAR, H, None, H - timedelta(days=3), CFG).teste


def test_nao_repete_o_bloco_logo_a_seguir():
    ant = Estimulo(H - timedelta(days=30), H - timedelta(days=10), ("vo2max",), "vo2max", False, H - timedelta(days=32))
    assert avaliar_estagnacao(250, 250, 90, LIMIAR, H, ant, None, CFG) is None
    ant2 = Estimulo(H - timedelta(days=100), H - timedelta(days=80), ("vo2max",), "vo2max", False, H - timedelta(days=102))
    assert avaliar_estagnacao(250, 250, 90, LIMIAR, H, ant2, None, CFG) is not None


def test_plano_usa_os_tipos_do_bloco():
    a = completar(CENARIOS["avancado_com_tudo_ftp"], HOJE, CFG)
    lib = carregar_lib()
    normal = gerar(a, lib, CFG, inicio=INICIO)
    s = next(s for s in normal.semanas if s.fase in ("base", "construcao") and s.numero > 1)
    est = Estimulo(s.inicio, s.inicio + timedelta(days=13), ("vo2max", "anaerobio"), "vo2max", True, INICIO)
    p = gerar(a, lib, CFG, inicio=INICIO, estimulo=est)
    chaves = [t for t in p.treinos() if est.inicio <= t.data <= est.fim and t.papel == "sessao_chave"]
    assert chaves and all(t.treino.tipo in ("vo2max", "anaerobio") for t in chaves)
    assert any(t.papel == "teste" for t in p.treinos() if est.inicio <= t.data <= est.inicio + timedelta(days=6))
    assert any("estímulo" in n for s2 in p.semanas for n in s2.notas)
