"""Regresso depois de uma paragem (doença, lesão, pausa) (D-106).

Depois de parar, não se retoma o plano como se nada fosse:
- dias "leves": só resistência/recuperação curta, sem intensidade;
- dias "progressivos": volta a intensidade, mas as sessões-chave ficam mais fáceis;
- quanto mais dias parado, mais longa a janela; doença e lesão alongam a fase leve.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from ww.config import Config
from ww.perfil import Paragem


@dataclass(frozen=True)
class Janela:
    parado: frozenset[date]
    leves: frozenset[date]
    progressivos: frozenset[date]


def janela_regresso(p: Paragem, cfg: Config) -> Janela:
    r = cfg.regresso
    n = p.dias()
    faixa = next((f for f in r.faixas if n <= f.ate_dias), r.faixas[-1])
    leves = faixa.leves
    if p.motivo in ("doenca", "lesao"):
        leves = round(leves * r.fator_doenca)
    d1 = p.fim + timedelta(days=1)
    return Janela(
        parado=frozenset(p.inicio + timedelta(days=k) for k in range(n)),
        leves=frozenset(d1 + timedelta(days=k) for k in range(leves)),
        progressivos=frozenset(d1 + timedelta(days=leves + k) for k in range(faixa.progressivos)),
    )


def estado_regresso(p: Paragem | None, dia: date, cfg: Config) -> dict[str, Any] | None:
    """Em que ponto está o atleta num dia: parado, leve ou progressivo (com o n.º do dia e o total)."""
    if p is None:
        return None
    j = janela_regresso(p, cfg)
    total = len(j.leves) + len(j.progressivos)
    if dia in j.parado:
        return {"fase": "parado", "dia": (dia - p.inicio).days + 1, "total": total, "motivo": p.motivo,
                "inicio": p.inicio.isoformat(), "fim": p.fim.isoformat()}
    for fase, dias in (("leve", j.leves), ("progressivo", j.progressivos)):
        if dia in dias:
            return {"fase": fase, "dia": (dia - p.fim).days, "total": total, "motivo": p.motivo,
                    "inicio": p.inicio.isoformat(), "fim": p.fim.isoformat()}
    return None
