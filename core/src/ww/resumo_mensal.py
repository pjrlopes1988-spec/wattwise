"""Resumo mensal da evolução (D-111): o mês contra o anterior, recordes, FTP, cumprimento e projeção.

Só agrega e compara; frases feitas por regras (sem LLM). Valores em motor.yaml (secção resumo_mensal).
"""

from __future__ import annotations

import calendar
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from ww.config import Config
from ww.cumprimento import ResumoDias
from ww.progresso import Recorde, Volta, _melhor

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]


@dataclass(frozen=True)
class ResumoMes:
    mes: str                    # "AAAA-MM"
    em_curso: bool
    voltas: int
    horas: float
    carga: float
    dias_treino: int
    anterior_voltas: int
    anterior_horas: float
    anterior_carga: float
    recordes: tuple[Recorde, ...]
    eftp_inicio: float | None
    eftp_fim: float | None
    cumprimento: ResumoDias | None
    sessoes: Mapping[str, int]  # resultado do "como correu" (facil, bem, duro, falhou) → n.º
    destaques: tuple[str, ...]


def limites_mes(mes: str) -> tuple[date, date]:
    a, m = (int(x) for x in mes.split("-"))
    return date(a, m, 1), date(a, m, calendar.monthrange(a, m)[1])


def nome_mes(mes: str) -> str:
    a, m = (int(x) for x in mes.split("-"))
    return f"{MESES[m - 1]} de {a}"


def _totais(voltas: Sequence[Volta], ini: date, fim: date) -> tuple[int, float, float, int]:
    xs = [v for v in voltas if ini <= v.data <= fim]
    return (len(xs), round(sum(v.duracao_s for v in xs) / 3600, 1), sum(v.carga or 0.0 for v in xs),
            len({v.data for v in xs}))


def _h(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def _dur(s: int) -> str:
    return f"{s} s" if s < 60 else f"{s // 60} min"


def resumo_mes(voltas: Sequence[Volta], mes: str, *, hoje: date, eftp_inicio: float | None, eftp_fim: float | None,
               cumprimento: ResumoDias | None, sessoes: Mapping[str, int], cfg: Config) -> ResumoMes:
    c = cfg.resumo_mensal
    ini, fim = limites_mes(mes)
    ate = min(fim, hoje)
    ini_ant = (ini - timedelta(days=1)).replace(day=1)
    n, horas, carga, dias = _totais(voltas, ini, ate)
    na, ha, ca, _ = _totais(voltas, ini_ant, ini - timedelta(days=1))
    recs = []
    for d in cfg.progresso.duracoes_curva_s:
        novo = _melhor(voltas, d, ini, ate)
        antes = _melhor(voltas, d, None, ini - timedelta(days=1))
        if novo and antes and novo[0] > antes[0]:
            recs.append(Recorde(d, novo[0], antes[0], novo[1]))

    dest: list[str] = []
    if n:
        if eftp_inicio and eftp_fim:
            dif = round(eftp_fim - eftp_inicio)
            if dif >= c.ftp_destaque_w:
                dest.append(f"O teu FTP estimado subiu +{dif} W ({round(eftp_inicio)} → {round(eftp_fim)} W).")
            elif dif <= -c.ftp_destaque_w:
                dest.append(f"O teu FTP estimado desceu {dif} W ({round(eftp_inicio)} → {round(eftp_fim)} W).")
            else:
                dest.append(f"O teu FTP estimado manteve-se ({round(eftp_fim)} W).")
        if recs:
            lista = ", ".join(f"{_dur(r.duracao_s)} ({round(r.potencia)} W)" for r in recs)
            dest.append(f"{'Novo recorde' if len(recs) == 1 else f'{len(recs)} recordes'} de potência: {lista}.")
        if ha > 0:
            var = round((horas - ha) / ha * 100)
            if abs(var) >= c.variacao_destaque_pct:
                dest.append(f"{'Mais' if var > 0 else 'Menos'} {abs(var)}% de horas do que no mês anterior ({_h(horas)} h contra {_h(ha)} h).")
        if cumprimento and cumprimento.pct is not None:
            if cumprimento.pct >= c.cumprimento_bom_pct:
                dest.append(f"Cumpriste {cumprimento.pct}% da carga planeada: é a regularidade que te faz evoluir.")
            else:
                dest.append(f"Cumpriste {cumprimento.pct}% da carga planeada. Se o plano está difícil de encaixar, "
                            "ajusta a disponibilidade no Perfil.")
        duros = sessoes.get("duro", 0) + sessoes.get("falhou", 0)
        total = sum(sessoes.values())
        if total and duros / total >= c.fracao_sessoes_duras_aviso:
            dest.append("Muitas sessões de qualidade foram duras ou ficaram por acabar: a dificuldade já foi ajustada.")
    return ResumoMes(mes, hoje <= fim, n, horas, carga, dias, na, ha, ca, tuple(recs), eftp_inicio, eftp_fim,
                     cumprimento, dict(sessoes), tuple(dest))


def projetar_ftp(eftp_antes: float | None, eftp_agora: float | None, hoje: date, data_prova: date,
                 cfg: Config) -> float | None:
    """FTP previsto no dia da prova se a tendência das últimas semanas continuar.
    Só com tendência positiva; a subida por semana e o horizonte têm limites (ninguém melhora sempre ao mesmo ritmo)."""
    c = cfg.resumo_mensal
    if not eftp_antes or not eftp_agora or eftp_agora <= eftp_antes or data_prova <= hoje:
        return None
    por_semana = min((eftp_agora - eftp_antes) / c.semanas_tendencia, eftp_agora * c.max_pct_semana / 100)
    semanas = min((data_prova - hoje).days / 7, c.max_semanas_projecao)
    return round(eftp_agora + por_semana * semanas)
