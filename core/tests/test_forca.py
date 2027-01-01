"""Força e mobilidade (D-114)."""
from dataclasses import replace
from datetime import date, timedelta

from ww.config import carregar
from ww.forca import exercicios, mobilidade, planear_forca, sessao
from ww.perfil import Atleta, Equipamento, Objetivo, Prova
from ww.plano import gerar
from ww.treinos import carregar as carregar_lib

LIB = carregar_lib()

CFG = carregar()
HOJE = date(2027, 1, 4)   # segunda


def _atleta(**kw):
    a = Atleta("Teste", date(1985, 6, 2), "M", 74, "intermedio", "estrada", Objetivo("ftp"),
               (60, 90, 60, 90, 0, 120, 240), 6, Equipamento(True, True, True), forca_local="ginasio",
               forca_desde=HOJE - timedelta(days=60))
    return replace(a, **kw)


def test_catalogo_completo():
    ex = exercicios()
    for b in CFG.forca.blocos.values():
        for e in b.exercicios:
            assert e in ex["forca"] or e in ex["core"]
    for k in ("forca", "core"):
        assert all(v["casa"] and v["ginasio"] and v["dica"] for v in ex[k].values())
    for r in (CFG.forca.mobilidade_curta, CFG.forca.mobilidade_longa):
        assert all(e in ex["mobilidade"] for e in r.exercicios)


def _plano(a, provas=(), condicao=40):
    a = replace(a, provas=provas)
    return gerar(a, LIB, CFG, inicio=HOJE, condicao_inicial=condicao), a


def test_sessoes_por_fase_e_regras_de_dias():
    p, a = _plano(_atleta(), condicao=0)          # arranque a frio: começa pela base
    f = planear_forca(p, a, CFG)
    treinos = {t.data: t for t in p.treinos()}
    for s in p.semanas:
        dias = sorted(d for d in f if s.inicio <= d < s.inicio + timedelta(days=7))
        assert len(dias) <= CFG.forca.sessoes_por_fase[s.fase]
        if s.fase == "recuperacao":
            assert not dias
        for x, y in zip(dias, dias[1:]):
            assert (y - x).days >= CFG.forca.dias_entre_sessoes
        for d in dias:
            assert a.disponibilidade[d.weekday()] > 0 and d.weekday() != a.dia_longo
            amanha = treinos.get(d + timedelta(days=1))
            assert not (amanha and (amanha.alta_intensidade or amanha.papel in ("prova", "teste")))
    base = [s for s in p.semanas if s.fase == "base"]
    assert base and any(sum(1 for d in f if s.inicio <= d < s.inicio + timedelta(days=7)) == 2 for s in base)


def test_sem_forca_antes_da_prova_e_adaptacao_no_inicio():
    prova = Prova("Volta", HOJE + timedelta(days=60), "A")
    p, a = _plano(_atleta(forca_desde=HOJE), (prova,))
    f = planear_forca(p, a, CFG)
    assert not any(0 <= (prova.data - d).days <= CFG.forca.dias_sem_forca_antes_prova["A"] for d in f)
    primeiras = [b for d, b in f.items() if d < HOJE + timedelta(days=14)]
    assert primeiras and set(primeiras) == {"adaptacao"}
    assert planear_forca(p, replace(a, forca_local=None), CFG) == {}


def test_sessao_casa_e_ginasio_e_dia_amarelo():
    g = sessao("forca", "ginasio", CFG)
    c = sessao("forca", "casa", CFG)
    assert g["exercicios"][0]["nome"] != c["exercicios"][0]["nome"] and g["series"] == 3
    assert "3 s" in c["exercicios"][0]["prescricao"]
    assert any("s" in e["prescricao"] and "×" in e["prescricao"] for e in g["exercicios"] if e["id"] == "prancha_lateral")
    assert sessao("forca", "ginasio", CFG, series_menos=1)["series"] == 2
    bul = next(e for e in c["exercicios"] if e["id"] == "afundo_bulgaro")
    assert "cada perna" in bul["prescricao"]
    assert "cada" not in next(e for e in g["exercicios"] if e["id"] == "agachamento")["prescricao"]


def test_mobilidade_curta_com_treino_longa_no_descanso():
    curta, longa = mobilidade(True, CFG), mobilidade(False, CFG)
    assert curta["minutos"] < longa["minutos"] and len(curta["exercicios"]) < len(longa["exercicios"])


def test_cada_exercicio_tem_boneco_na_app():
    from pathlib import Path
    tsx = (Path(__file__).parents[2] / "mobile" / "src" / "componentes" / "Boneco.tsx").read_text(encoding="utf-8")
    ex = exercicios()
    for k in ("forca", "core", "mobilidade"):
        for i in ex[k]:
            assert f'"{i}":{{' in tsx, i
