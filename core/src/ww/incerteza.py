"""Quão aproximada é cada carga, e a Condição que dela resulta (D-121).

A fórmula da carga não muda. O que se mostra é a incerteza que vem dos dados de entrada:
- FTP estimado ou antigo: a carga por potência depende do FTP ao quadrado (±5% de FTP ≈ −9/+11% de carga);
- carga por FC: calor, desidratação e cafeína mexem na FC (fiabilidade sessão a sessão CV ~11–16%, Wallace 2014);
- carga só pela sensação: a menos precisa.
A Condição herda a incerteza das cargas dos últimos ~42 dias, pesadas como na própria média.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import date

from ww.config import Config


def motivo_aproximada(fonte: str | None, estimada: bool, ftp_idade_dias: int | None, cfg: Config) -> str | None:
    """None se a carga é tão boa quanto possível; senão o motivo."""
    i = cfg.incerteza
    if fonte == "potencia":
        if estimada:
            return "ftp_estimado"
        if ftp_idade_dias is not None and ftp_idade_dias > i.ftp_antigo_dias:
            return "ftp_antigo"
        return None
    if fonte in ("fc", "fc_personalizado"):
        return "fc"
    if fonte == "rpe":
        return "sensacao"
    return None


def incerteza_pct(motivo: str | None, cfg: Config) -> float:
    i = cfg.incerteza
    return {None: 0.0, "ftp_estimado": i.potencia_ftp_incerto_pct, "ftp_antigo": i.potencia_ftp_incerto_pct,
            "fc": i.fc_pct, "sensacao": i.rpe_pct}.get(motivo, 0.0)


def incerteza_condicao_pct(voltas: Iterable[tuple[date, float, float]], hoje: date, cfg: Config) -> float:
    """voltas: (data, carga, incerteza %). Média das incertezas pesada pela carga e pelo peso na Condição."""
    tau = cfg.carga_forma.constante_condicao_dias
    num = den = 0.0
    for d, carga, pct in voltas:
        idade = (hoje - d).days
        if idade < 0 or carga <= 0:
            continue
        w = carga * math.exp(-idade / tau)
        num += w * pct
        den += w
    return round(num / den, 1) if den else 0.0


def aviso_fc_vs_potencia(carga: float | None, carga_fc: float | None, minutos: float, cfg: Config) -> bool:
    """A FC pediu bem mais do que a potência explica (calor, cansaço, pouca água ou valores de FC desatualizados)."""
    i = cfg.incerteza
    if not carga or carga_fc is None or minutos < i.diferenca_minimo_min:
        return False
    return (carga_fc - carga) / carga * 100 > i.diferenca_fc_potencia_pct


def sono_habitual(noites: dict[date, float], ate: date, cfg: Config) -> float | None:
    """Mediana das noites das últimas semanas (sem a de hoje)."""
    s = cfg.sono
    xs = sorted(v for d, v in noites.items() if 0 < (ate - d).days <= s.janela_habitual_dias and v)
    if len(xs) < s.minimo_noites_habitual:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2
