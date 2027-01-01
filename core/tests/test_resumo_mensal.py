"""Resumo mensal da evolução (D-111)."""
from datetime import date

from ww.config import carregar
from ww.cumprimento import ResumoDias
from ww.progresso import Volta
from ww.resumo_mensal import limites_mes, projetar_ftp, resumo_mes

CFG = carregar()


def _v(d, horas=2.0, carga=100.0, esf=()):
    return Volta(d, int(horas * 3600), carga, tuple(esf), None)


VOLTAS = [
    _v(date(2026, 11, 5), 1.5, 80, [(300, 280.0), (1200, 250.0)]),
    _v(date(2026, 11, 20), 2.0, 110, [(300, 285.0), (1200, 252.0)]),
    _v(date(2026, 12, 3), 2.5, 140, [(300, 300.0), (1200, 249.0)]),
    _v(date(2026, 12, 14), 3.0, 160, [(300, 290.0), (1200, 262.0)]),
    _v(date(2026, 12, 28), 1.0, 60, [(5, 900.0)]),
]


def test_limites_do_mes():
    assert limites_mes("2026-12") == (date(2026, 12, 1), date(2026, 12, 31))
    assert limites_mes("2027-02") == (date(2027, 2, 1), date(2027, 2, 28))


def test_totais_comparacao_e_recordes():
    r = resumo_mes(VOLTAS, "2026-12", hoje=date(2027, 1, 1), eftp_inicio=250, eftp_fim=258,
                   cumprimento=ResumoDias(92, 10, 1, 1, 2, 0), sessoes={"bem": 4, "duro": 1}, cfg=CFG)
    assert (r.voltas, r.horas, round(r.carga)) == (3, 6.5, 360)
    assert (r.anterior_voltas, r.anterior_horas, round(r.anterior_carga)) == (2, 3.5, 190)
    assert [x.duracao_s for x in r.recordes] == [300, 1200]          # 5 s não conta: não havia histórico antes
    assert r.recordes[0].potencia == 300 and r.recordes[0].anterior == 285
    assert r.eftp_inicio == 250 and r.eftp_fim == 258 and not r.em_curso
    textos = " ".join(r.destaques)
    assert "FTP" in textos and "+8 W" in textos and "recorde" in textos.lower() and "92%" in textos


def test_mes_em_curso_e_mes_vazio():
    r = resumo_mes(VOLTAS, "2026-12", hoje=date(2026, 12, 20), eftp_inicio=None, eftp_fim=None,
                   cumprimento=None, sessoes={}, cfg=CFG)
    assert r.em_curso and r.voltas == 2
    v = resumo_mes(VOLTAS, "2026-10", hoje=date(2027, 1, 1), eftp_inicio=None, eftp_fim=None, cumprimento=None, sessoes={}, cfg=CFG)
    assert v.voltas == 0 and v.destaques == ()


def test_projecao_so_com_tendencia_positiva_e_com_limite():
    c = CFG.resumo_mensal
    h = date(2027, 1, 1)
    assert projetar_ftp(250, 250, h, date(2027, 4, 1), CFG) is None
    assert projetar_ftp(250, 240, h, date(2027, 4, 1), CFG) is None
    p = projetar_ftp(240, 250, h, date(2027, 3, 1), CFG)
    semanas = (date(2027, 3, 1) - h).days / 7
    assert p == round(250 + min(10 / c.semanas_tendencia, 250 * c.max_pct_semana / 100) * semanas)
    longe = projetar_ftp(200, 250, h, date(2028, 1, 1), CFG)         # subida enorme e prova longe: limitada
    assert longe == round(250 * (1 + c.max_pct_semana / 100 * c.max_semanas_projecao))
