"""Treino feito comparado com o planeado (D-100).

Determinístico: compara a carga feita no dia com a do treino que a app propôs para esse dia.
Os limites estão em config/motor.yaml (cumprimento).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from ww.config import Config

Codigo = Literal["cumprido", "aquem", "acima", "descanso_leve", "treinou_no_descanso"]


@dataclass(frozen=True)
class Cumprimento:
    codigo: Codigo
    carga_feita: int
    carga_planeada: int
    pct: int | None          # carga feita em % da planeada (None em dia de descanso)


def avaliar_cumprimento(carga_feita: float, carga_planeada: float, cfg: Config) -> Cumprimento | None:
    """None se ainda não houve voltas no dia."""
    c = cfg.cumprimento
    if carga_feita <= 0:
        return None
    if carga_planeada <= 0:
        cod: Codigo = "descanso_leve" if carga_feita <= c.carga_tolerada_descanso else "treinou_no_descanso"
        return Cumprimento(cod, round(carga_feita), 0, None)
    r = carga_feita / carga_planeada
    cod = "aquem" if r < c.aquem_abaixo_de else "acima" if r > c.acima_de else "cumprido"
    return Cumprimento(cod, round(carga_feita), round(carga_planeada), round(r * 100))


@dataclass(frozen=True)
class ResumoDias:
    pct: int | None          # carga feita em % da planeada, no conjunto dos dias
    cumpridos: int
    aquem: int
    acima: int
    falhados: int            # dias com treino planeado e sem volta nenhuma
    no_descanso: int         # dias de descanso com carga acima da tolerada


def resumir_dias(dias: list[tuple[float, float]], cfg: Config) -> ResumoDias:
    """dias: (carga feita, carga planeada) de cada dia já terminado (ou de hoje, se já houver volta)."""
    conta = {"cumprido": 0, "aquem": 0, "acima": 0, "treinou_no_descanso": 0}
    falhados = 0
    for feita, planeada in dias:
        c = avaliar_cumprimento(feita, planeada, cfg)
        if c is None:
            falhados += planeada > 0
        elif c.codigo in conta:
            conta[c.codigo] += 1
    plan = sum(p for _, p in dias)
    pct = round(sum(f for f, _ in dias) / plan * 100) if plan > 0 else None
    return ResumoDias(pct, conta["cumprido"], conta["aquem"], conta["acima"], falhados, conta["treinou_no_descanso"])


@dataclass(frozen=True)
class SemanaCumprimento:
    inicio: date
    feita: int
    planeada: int
    resumo: ResumoDias


def semanas_cumprimento(dias: dict[date, tuple[float, float]], hoje: date, n: int, cfg: Config) -> list[SemanaCumprimento]:
    """As últimas `n` semanas (segunda a domingo) com dias conhecidos: (carga feita, carga planeada) por dia.
    Quem chama só passa os dias já avaliáveis (hoje só se já houver volta)."""
    from datetime import timedelta
    seg = hoje - timedelta(days=hoje.weekday())
    out = []
    for k in range(n - 1, -1, -1):
        ini = seg - timedelta(days=7 * k)
        xs = [v for d, v in dias.items() if ini <= d < ini + timedelta(days=7)]
        if not xs or not any(f or p for f, p in xs):
            continue
        out.append(SemanaCumprimento(ini, round(sum(f for f, _ in xs)), round(sum(p for _, p in xs)), resumir_dias(xs, cfg)))
    return out
