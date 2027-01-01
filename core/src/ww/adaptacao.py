"""A dificuldade ajusta-se ao que o atleta consegue (D-103).

1. Cada sessão de qualidade é classificada pelos intervalos (D-101) e pela sensação do atleta (1 a 10):
   fácil, bem, duro ou falhou. Sem intervalos nem sensação, não conta; se nenhum intervalo foi
   encontrado, o atleta fez outro treino e também não conta.
2. Por tipo de treino (sweet spot, limiar, VO2máx…), sessões seguidas mudam o ajuste:
   N falhadas/duras seguidas descem um nível; N fáceis, ou M bem/fáceis seguidas, sobem um nível.
   Depois de cada mudança a contagem desse tipo recomeça. O ajuste fica entre os limites.
3. O plano soma o ajuste do tipo ao nível de dificuldade que escolhe (plano.gerar).
Determinístico: o mesmo histórico dá sempre o mesmo ajuste. Parâmetros em motor.yaml (adaptacao).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from ww.config import Config

Resultado = Literal["facil", "bem", "duro", "falhou"]


@dataclass(frozen=True)
class Evento:
    data: date
    tipo: str
    delta: int          # +1 sobe, -1 desce
    ajuste: int         # ajuste do tipo depois da mudança
    motivo: str         # "falhou" (sessões falhadas/duras) ou "facil" (sessões fáceis/bem)


def classificar_sessao(no_alvo: int, total: int, nao_feitos: int, rpe: int | None, cfg: Config) -> Resultado | None:
    a = cfg.adaptacao
    if total and nao_feitos == total:
        return None                                  # fez outro treino
    if not total and rpe is None:
        return None
    frac = no_alvo / total if total else None
    if (rpe is not None and rpe >= a.rpe_falhou_min) or nao_feitos or (frac is not None and frac < a.no_alvo_falhou):
        return "falhou"
    if (rpe is not None and rpe >= a.rpe_duro_min) or (frac is not None and frac < a.no_alvo_bem):
        return "duro"
    if rpe is not None and rpe <= a.rpe_facil_max:
        return "facil"
    return "bem"


def ajustes_por_tipo(historico: list[tuple[date, str, Resultado]], cfg: Config) -> tuple[dict[str, int], list[Evento]]:
    """historico: (dia, tipo, resultado) das sessões classificadas, por qualquer ordem."""
    a = cfg.adaptacao
    aj: dict[str, int] = {}
    seq: dict[str, list[Resultado]] = {}
    eventos: list[Evento] = []
    for d, tipo, r in sorted(historico, key=lambda x: (x[0], x[1])):
        xs = seq.setdefault(tipo, [])
        xs.append(r)
        delta, motivo = 0, ""
        if len(xs) >= a.falhas_para_descer and all(x in ("falhou", "duro") for x in xs[-a.falhas_para_descer:]) \
                and "falhou" in xs[-a.falhas_para_descer:]:
            delta, motivo = -1, "falhou"
        elif len(xs) >= a.faceis_para_subir and all(x == "facil" for x in xs[-a.faceis_para_subir:]):
            delta, motivo = 1, "facil"
        elif len(xs) >= a.bons_para_subir and all(x in ("facil", "bem") for x in xs[-a.bons_para_subir:]):
            delta, motivo = 1, "facil"
        if delta:
            novo = max(a.ajuste_min, min(a.ajuste_max, aj.get(tipo, 0) + delta))
            if novo != aj.get(tipo, 0):
                aj[tipo] = novo
                eventos.append(Evento(d, tipo, delta, novo, motivo))
            seq[tipo] = []
    return {t: v for t, v in aj.items() if v}, eventos
