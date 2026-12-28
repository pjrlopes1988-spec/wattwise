"""Dados do ecrã Progresso (D-089).

Só agrega o que já está guardado de cada volta (duração, carga, melhores esforços, tempo em zonas) e do bem-estar.
Tudo determinístico; as janelas vêm de config/motor.yaml (secção progresso).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from ww.metrics.aerobio import seiler


@dataclass(frozen=True)
class Volta:
    data: date
    duracao_s: int
    carga: float | None
    esforcos: tuple[tuple[int, float], ...]     # (duração s, melhor potência média W)
    zonas_potencia: Sequence[int] | None        # 7 zonas, segundos


@dataclass(frozen=True)
class Semana:
    inicio: date      # segunda-feira
    horas: float
    carga: float
    voltas: int


@dataclass(frozen=True)
class PontoCurva:
    duracao_s: int
    atual: float | None       # melhor na janela recente
    anterior: float | None    # melhor na janela de igual tamanho imediatamente antes


@dataclass(frozen=True)
class Recorde:
    duracao_s: int
    potencia: float
    anterior: float
    data: date


@dataclass(frozen=True)
class Zonas:
    segundos: tuple[int, ...]
    baixa_s: int
    limiar_s: int
    alta_s: int
    voltas: int


@dataclass(frozen=True)
class Tendencia:
    media_7d: float | None
    media_28d: float | None
    serie: tuple[tuple[date, float], ...]


def _segunda(d: date) -> date:
    return d - timedelta(days=d.weekday())


def semanas(voltas: Iterable[Volta], hoje: date, n: int) -> list[Semana]:
    """As últimas `n` semanas (segunda a domingo), a acabar na semana de hoje; semanas sem voltas também aparecem."""
    primeira = _segunda(hoje) - timedelta(weeks=n - 1)
    acc = {primeira + timedelta(weeks=i): [0.0, 0.0, 0] for i in range(n)}
    for v in voltas:
        k = _segunda(v.data)
        if k in acc and v.data <= hoje:
            acc[k][0] += v.duracao_s / 3600
            acc[k][1] += v.carga or 0.0
            acc[k][2] += 1
    return [Semana(k, round(h, 2), round(c, 1), int(n_)) for k, (h, c, n_) in acc.items()]


def _melhor(voltas: Iterable[Volta], duracao: int, de: date | None, ate: date) -> tuple[float, date] | None:
    """Melhor potência para `duracao` entre `de` (inclusive; None = desde sempre) e `ate` (inclusive)."""
    best: tuple[float, date] | None = None
    for v in voltas:
        if v.data > ate or (de is not None and v.data < de):
            continue
        for d, p in v.esforcos:
            if d == duracao and (best is None or p > best[0]):
                best = (p, v.data)
    return best


def curva(voltas: Sequence[Volta], hoje: date, janela_dias: int, duracoes: Sequence[int]) -> list[PontoCurva]:
    """Melhor esforço por duração nos últimos `janela_dias` (hoje incluído) e nos `janela_dias` antes desses."""
    ini = hoje - timedelta(days=janela_dias - 1)
    ini_ant = ini - timedelta(days=janela_dias)
    out = []
    for d in duracoes:
        a = _melhor(voltas, d, ini, hoje)
        b = _melhor(voltas, d, ini_ant, ini - timedelta(days=1))
        out.append(PontoCurva(d, a[0] if a else None, b[0] if b else None))
    return out


def recordes(voltas: Sequence[Volta], hoje: date, dias: int, duracoes: Sequence[int]) -> list[Recorde]:
    """Durações em que o melhor dos últimos `dias` supera tudo o que havia antes (precisa de histórico anterior)."""
    ini = hoje - timedelta(days=dias - 1)
    out = []
    for d in duracoes:
        novo = _melhor(voltas, d, ini, hoje)
        antes = _melhor(voltas, d, None, ini - timedelta(days=1))
        if novo and antes and novo[0] > antes[0]:
            out.append(Recorde(d, novo[0], antes[0], novo[1]))
    return out


def zonas(voltas: Iterable[Volta], hoje: date, dias: int, ultima_zona: Sequence[int]) -> Zonas:
    """Tempo em cada uma das 7 zonas de potência nos últimos `dias`, e o mesmo em 3 zonas (Seiler)."""
    ini = hoje - timedelta(days=dias - 1)
    tot = [0] * 7
    n = 0
    for v in voltas:
        if v.zonas_potencia and ini <= v.data <= hoje:
            for i, s in enumerate(v.zonas_potencia[:7]):
                tot[i] += int(s)
            n += 1
    s3 = seiler(tot, (ultima_zona[0], ultima_zona[1]))
    return Zonas(tuple(tot), s3.baixa_s, s3.limiar_s, s3.alta_s, n)


MEDICOES = ("rmssd", "fc_repouso", "fc_sono", "sono_h")


def bem_estar(dados: Mapping[date, Mapping[str, Any]], hoje: date, dias: int) -> dict[str, Tendencia]:
    """VFC (rMSSD), FC de repouso, FC média durante o sono e horas de sono: a série dos últimos `dias` e as médias de 7 e 28 dias."""
    ini = hoje - timedelta(days=dias - 1)
    out = {}
    for k in MEDICOES:
        serie = tuple(sorted((d, float(x[k])) for d, x in dados.items() if ini <= d <= hoje and x.get(k) is not None))

        def media(n: int) -> float | None:
            vals = [x for d, x in serie if d > hoje - timedelta(days=n)]
            return sum(vals) / len(vals) if vals else None
        out[k] = Tendencia(media(7), media(28), serie)
    return out
